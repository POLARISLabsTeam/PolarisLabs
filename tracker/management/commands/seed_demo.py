from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from tracker.models import Activity, Bin, CollectionRequest, Department, DisposalRecord, Hospital, Issue, User, WasteCategory, WasteEntry

class Command(BaseCommand):
    help = 'Create an idempotent fictional demo dataset. Does not overwrite existing accounts.'
    @transaction.atomic
    def handle(self, *args, **options):
        if User.objects.filter(username='supervisor').exists():
            self.stdout.write('Demo account already exists; no data or passwords changed.')
            return
        if User.objects.exists() or WasteEntry.objects.exists():
            raise CommandError('Seed demo only into an empty application database.')
        categories = [WasteCategory.objects.get_or_create(code=c)[0] for c in WasteCategory.Code.values]
        admin = User.objects.create_user(username='supervisor', password='BioTrackDemo!2026', first_name='Aarav', last_name='Shah', role='admin')
        worker = User.objects.create_user(username='sanitation', password='BioTrackDemo!2026', first_name='Ravi', last_name='Kumar', role='sanitation')
        second_worker = User.objects.create_user(username='sanitation2', password='BioTrackDemo!2026', first_name='Meera', last_name='Das', role='sanitation')
        now = timezone.localtime()
        hospitals = [('City General Hospital','Central Avenue, Pune'),('Greenview Medical Centre','Park Road, Pune'),('Riverside Hospital','River Road, Pune')]
        counter = 0
        for hi, (name,address) in enumerate(hospitals):
            hospital = Hospital.objects.create(name=name,address=address)
            for di, department_name in enumerate(['Emergency','Pathology']):
                dept = Department.objects.create(hospital=hospital,name=department_name)
                username = 'hospital' if hi == 0 and di == 0 else f'hospital_{hi+1}_{di+1}'
                staff = User.objects.create_user(username=username,password='BioTrackDemo!2026',first_name='Priya' if username == 'hospital' else department_name,last_name='Nair' if username == 'hospital' else f'Team {hi+1}',role='hospital',hospital=hospital,department=dept)
                bins = [Bin.objects.create(code=f'H{hi+1}-{department_name[:2].upper()}-{c.code[:1].upper()}01',department=dept,category=c,capacity_kg=12) for c in categories]
                for days in range(6,-1,-1):
                    for ci, bin in enumerate(bins):
                        counter += 1
                        at = (now-timedelta(days=days)).replace(hour=3+ci,minute=15,second=0,microsecond=0)
                        if at > now: at = now
                        weight = Decimal(str(round((1.5 + ((counter*7)%24)/4) * [1.0,0.85,1.12,0.92,1.2,0.8,1.05][days],2)))
                        entry = WasteEntry.objects.create(bin=bin,created_by=staff,weight_kg=weight,notes='Fictional demo record',created_at=at)
                        Activity.objects.create(actor=staff,entry=entry,text=f'Waste recorded: {weight} kg in {bin.code}',created_at=at)
                        if days == 0 and ci == 3: continue
                        status = 'disposed' if days >= 2 else ('collected' if days == 1 else ['requested','assigned','in_progress'][ci])
                        assignee = worker if (hi == 0 or counter%2 == 0) else second_worker
                        collected_at = at + timedelta(hours=1) if status in ['collected','disposed'] else None
                        task = CollectionRequest.objects.create(entry=entry,assigned_to=None if status=='requested' else assignee,status=status,
                            special=days==0 and ci==0,instructions='Use the designated service entrance.' if ci else 'Priority pickup requested; coordinate with the ward.',
                            due_at=at+timedelta(hours=2) if days else now+timedelta(hours=ci+1),requested_at=at+timedelta(minutes=10),
                            collected_at=collected_at,confirmed_bin=bin.code if collected_at else '')
                        if collected_at: Activity.objects.create(actor=assignee,entry=entry,text=f'{task}: collected - bin confirmed',created_at=collected_at)
                        if status == 'disposed':
                            DisposalRecord.objects.create(collection=task,recorded_by=admin,facility='Demo Treatment Facility',method='Demo treatment record',reference=f'DEMO-{task.pk:05d}',disposed_at=at+timedelta(hours=3))
                            Activity.objects.create(actor=admin,entry=entry,text=f'{task}: disposal recorded',created_at=at+timedelta(hours=3))
        task = CollectionRequest.objects.filter(assigned_to=worker,status='in_progress').first()
        Issue.objects.create(task=task,reported_by=worker,description='Service entrance is temporarily obstructed. Please coordinate access with the ward.')
        Activity.objects.create(actor=worker,entry=task.entry,text=f'{task}: issue reported')
        self.stdout.write(self.style.SUCCESS('Demo ready: supervisor / hospital / sanitation. Password for all: BioTrackDemo!2026'))
