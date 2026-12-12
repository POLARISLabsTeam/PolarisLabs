from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from .models import Activity, Bin, CollectionRequest, DisposalRecord, Issue, User, WasteEntry

OPEN = ['requested', 'assigned', 'in_progress']

def entries_for(user):
    qs = WasteEntry.objects.select_related('bin__department__hospital', 'bin__category', 'created_by', 'collection')
    if user.role == User.Role.ADMIN: return qs
    if user.role == User.Role.HOSPITAL:
        return qs.filter(bin__department_id=user.department_id, bin__department__hospital_id=user.hospital_id) if user.department_id and user.hospital_id else qs.none()
    return qs.filter(collection__assigned_to=user)

def tasks_for(user):
    return CollectionRequest.objects.filter(entry__in=entries_for(user)).select_related('entry__bin__department__hospital', 'entry__bin__category', 'assigned_to', 'disposal')

def log(user, entry, text): Activity.objects.create(actor=user, entry=entry, text=text)

def kg(qs, field='weight_kg'): return qs.aggregate(total=Sum(field))['total'] or Decimal('0.00')

@transaction.atomic
def add_waste(user, data):
    if user.role != User.Role.HOSPITAL: raise PermissionDenied
    bin = Bin.objects.select_for_update().get(pk=data['bin'].pk)
    if not bin.active or bin.department_id != user.department_id or bin.department.hospital_id != user.hospital_id: raise PermissionDenied
    if data['weight_kg'] <= 0: raise ValidationError('Weight must be positive.')
    if bin.load_kg + data['weight_kg'] > bin.capacity_kg: raise ValidationError('This entry exceeds the available bin capacity. Request collection or select another bin.')
    entry = WasteEntry.objects.create(bin=bin, created_by=user, weight_kg=data['weight_kg'], notes=data['notes'])
    log(user, entry, f'Waste recorded: {entry.weight_kg} kg in {bin.code}')
    return entry

@transaction.atomic
def request_collection(user, data):
    if user.role != User.Role.HOSPITAL: raise PermissionDenied
    entry = WasteEntry.objects.select_for_update().get(pk=data['entry'].pk)
    if not entries_for(user).filter(pk=entry.pk).exists(): raise PermissionDenied
    if CollectionRequest.objects.filter(entry=entry).exists(): raise ValidationError('A collection already exists for this entry.')
    task = CollectionRequest.objects.create(entry=entry, due_at=data['due_at'], special=data['special'], instructions=data['instructions'])
    log(user, entry, f'{task}: collection requested' + (' - special handling' if task.special else ''))
    return task

@transaction.atomic
def change_task(user, task_id, action, data):
    task = CollectionRequest.objects.select_for_update().select_related('entry__bin').get(pk=task_id)
    if not tasks_for(user).filter(pk=task.pk).exists(): raise PermissionDenied
    if action == 'assign':
        if user.role != User.Role.ADMIN: raise PermissionDenied
        if task.status not in ['requested', 'assigned']: raise ValidationError('Only waiting or assigned tasks can be assigned.')
        staff = data['assigned_to']
        if staff.role != User.Role.SANITATION or not staff.is_active: raise ValidationError('Select active sanitation staff.')
        task.assigned_to = staff
        task.status = 'assigned'
        note = f'assigned to {staff}'
    elif action in ['start', 'collect']:
        if user.role != User.Role.SANITATION or task.assigned_to_id != user.pk: raise PermissionDenied
        if action == 'start':
            if task.status != 'assigned': raise ValidationError('Only assigned tasks can be started.')
            task.status = 'in_progress'
            note = 'collection started'
        else:
            if task.status not in ['assigned', 'in_progress']: raise ValidationError('This task cannot be collected again.')
            if data['bin_code'].strip() != task.entry.bin.code: raise ValidationError('Bin code does not match this task.')
            Bin.objects.select_for_update().get(pk=task.entry.bin_id)
            task.status = 'collected'
            task.collected_at = timezone.now()
            task.confirmed_bin = task.entry.bin.code
            note = 'collected - bin confirmed'
    elif action == 'dispose':
        if user.role != User.Role.ADMIN: raise PermissionDenied
        if task.status != 'collected': raise ValidationError('Only collected waste can be disposed.')
        DisposalRecord.objects.create(collection=task, recorded_by=user, **data)
        task.status = 'disposed'
        note = 'disposal recorded'
    elif action == 'issue':
        if user.role != User.Role.SANITATION: raise PermissionDenied
        Issue.objects.create(task=task, reported_by=user, description=data['description'])
        log(user, task.entry, f'{task}: issue reported')
        return task
    else: raise ValidationError('Unknown action.')
    task.save()
    log(user, task.entry, f'{task}: {note}')
    return task
