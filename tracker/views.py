import csv
from datetime import datetime, time, timedelta
from io import BytesIO
from functools import wraps
import qrcode
import qrcode.image.svg
from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import (AssignForm, BinForm, ConfirmForm, DepartmentForm, DisposalForm, HospitalForm,
                    IssueForm, ReportForm, RequestForm, ResolveForm, StaffForm, WasteForm)
from .models import Activity, Bin, CollectionRequest, Department, Hospital, Issue, User, WasteCategory
from .services import OPEN, add_waste, change_task, entries_for, kg, log, request_collection, tasks_for


def roles(*allowed):
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.user.role not in allowed: raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def day_start(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def login_view(request):
    if request.user.is_authenticated: return redirect('home')
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()[:150]
        key = 'login-fail:' + request.META.get('REMOTE_ADDR', '') + ':' + username.lower()
        failures = cache.get(key, 0)
        if failures >= 8: error = 'Too many attempts. Please try again in 10 minutes.'
        else:
            user = authenticate(request, username=username, password=request.POST.get('password', ''))
            if user:
                cache.delete(key)
                login(request, user)
                return redirect('home')
            cache.set(key, failures + 1, 600)
            error = 'The username or password is incorrect.'
    return render(request, 'login.html', {'error': error})

@require_POST
@login_required
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def home(request): return redirect('dashboard', role=request.user.role)

@login_required
def dashboard(request, role):
    user = request.user
    if role != user.role: raise PermissionDenied
    entries = entries_for(user)
    tasks = tasks_for(user)
    today = timezone.localdate()
    generated = kg(entries)
    collected = kg(entries.filter(collection__status__in=['collected', 'disposed']))
    disposed = kg(entries.filter(collection__status='disposed'))
    categories = []
    for cat in WasteCategory.objects.all().order_by('pk'):
        value = kg(entries.filter(bin__category=cat))
        categories.append({'label': str(cat), 'code': cat.code, 'kg': value, 'percent': round(value / generated * 100) if generated else 0})
    chart = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        chart.append({'label': day.strftime('%a'), 'date': day, 'generated': float(kg(entries.filter(created_at__gte=day_start(day), created_at__lt=day_start(day + timedelta(days=1))))),
                      'collected': float(kg(entries.filter(collection__collected_at__gte=day_start(day), collection__collected_at__lt=day_start(day + timedelta(days=1)))))})
    max_value = max([x['generated'] for x in chart] + [x['collected'] for x in chart] + [1])
    for x in chart:
        x['gen_height'] = round(x['generated'] / max_value * 100)
        x['col_height'] = round(x['collected'] / max_value * 100)
    bins = Bin.objects.select_related('category', 'department__hospital')
    if user.role == 'hospital': bins = bins.filter(department_id=user.department_id, department__hospital_id=user.hospital_id)
    if user.role == 'sanitation': bins = bins.filter(entries__in=entries).distinct()
    context = {'title': 'Overview' if role != 'sanitation' else 'My collections', 'section': 'dashboard',
        'generated': generated, 'collected': collected, 'disposed': disposed, 'pending': generated - collected,
        'awaiting_disposal': collected - disposed, 'categories': categories, 'chart': chart,
        'upcoming': tasks.filter(status__in=OPEN)[:5], 'recent': Activity.objects.filter(entry__in=entries).select_related('actor')[:6],
        'bins': list(bins[:4]), 'today': today, 'pending_count': tasks.filter(status__in=OPEN).count(),
        'today_count': tasks.filter(due_at__gte=day_start(today), due_at__lt=day_start(today + timedelta(days=1)), status__in=OPEN).count(),
        'completed_count': tasks.filter(status__in=['collected', 'disposed']).count(),
        'issue_count': Issue.objects.filter(task__in=tasks, resolved_at__isnull=True).count(),
        'hospital_count': Hospital.objects.count() if role == 'admin' else 1}
    return render(request, 'dashboard.html', context)

@roles('hospital')
def add_entry(request):
    form = WasteForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            entry = add_waste(request.user, form.cleaned_data)
            messages.success(request, f'{entry} recorded. You can now request collection.')
            return redirect('entries')
        except ValidationError as exc: form.add_error(None, exc)
    return render(request, 'form.html', {'form': form, 'title': 'Record waste', 'section': 'entries', 'intro': 'Choose the labelled bin and enter the measured waste weight.', 'submit': 'Save waste entry'})

@roles('hospital')
def new_request(request):
    initial = {'special': request.GET.get('special') == '1'}
    if request.GET.get('entry'): initial['entry'] = request.GET['entry']
    form = RequestForm(request.POST or None, user=request.user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        try:
            task = request_collection(request.user, form.cleaned_data)
            messages.success(request, 'Collection requested. Your supervisor can now assign the task.')
            return redirect('task', pk=task.pk)
        except ValidationError as exc: form.add_error(None, exc)
    return render(request, 'form.html', {'form': form, 'title': 'Request collection', 'section': 'tasks', 'intro': 'Each request tracks one waste entry through collection and disposal.', 'submit': 'Submit request'})

@login_required
def entries(request):
    return render(request, 'entries.html', {'entries': entries_for(request.user), 'section': 'entries', 'title': 'Waste history'})

@login_required
def tasks(request):
    qs = tasks_for(request.user)
    status = request.GET.get('status', '')
    if status == 'open': qs = qs.filter(status__in=OPEN)
    elif status == 'completed': qs = qs.filter(status__in=['collected', 'disposed'])
    elif status in CollectionRequest.Status.values: qs = qs.filter(status=status)
    return render(request, 'tasks.html', {'tasks': qs, 'title': 'Collection tasks', 'section': 'tasks', 'status': status})

@login_required
def task(request, pk):
    item = get_object_or_404(tasks_for(request.user), pk=pk)
    available = {}
    if request.user.role == 'admin':
        if item.status in ['requested', 'assigned']: available['assign'] = AssignForm(initial={'assigned_to': item.assigned_to})
        if item.status == 'collected': available['dispose'] = DisposalForm()
    if request.user.role == 'sanitation':
        if item.status == 'assigned': available['start'] = forms.Form()
        if item.status in ['assigned', 'in_progress']: available['collect'] = ConfirmForm()
        available['issue'] = IssueForm()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action not in available: raise PermissionDenied
        form = type(available[action])(request.POST)
        available[action] = form
        if form.is_valid():
            try:
                change_task(request.user, pk, action, form.cleaned_data)
                messages.success(request, 'Task updated successfully.')
                return redirect('task', pk=pk)
            except ValidationError as exc: form.add_error(None, exc)
    return render(request, 'task.html', {'task': item, 'actions': available, 'title': f'Collection {item}', 'section': 'tasks',
        'activity': Activity.objects.filter(entry=item.entry).select_related('actor'), 'issues': item.issues.all()})

@roles('admin', 'hospital')
def inventory(request):
    bins = Bin.objects.select_related('category', 'department__hospital')
    if request.user.role == 'hospital': bins = bins.filter(department=request.user.department, department__hospital=request.user.hospital)
    return render(request, 'inventory.html', {'bins': bins, 'title': 'Bins & inventory', 'section': 'inventory'})

@roles('admin', 'hospital', 'sanitation')
def bin_qr(request, pk):
    bin = get_object_or_404(Bin, pk=pk)
    if request.user.role == 'hospital' and (bin.department_id != request.user.department_id or bin.department.hospital_id != request.user.hospital_id): raise PermissionDenied
    if request.user.role == 'sanitation' and not tasks_for(request.user).filter(entry__bin=bin).exists(): raise PermissionDenied
    img = qrcode.make(bin.code, image_factory=qrcode.image.svg.SvgPathImage)
    buffer = BytesIO()
    img.save(buffer)
    return HttpResponse(buffer.getvalue(), content_type='image/svg+xml')

@roles('admin')
def directory(request, kind):
    choices = {'hospitals': (Hospital, HospitalForm, 'Hospitals'), 'departments': (Department, DepartmentForm, 'Departments'),
               'staff': (User, StaffForm, 'Staff'), 'bins': (Bin, BinForm, 'Bins')}
    if kind not in choices: raise PermissionDenied
    model, form_class, title = choices[kind]
    form = form_class(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            obj = form.save()
            log(request.user, None, f'{title}: added {obj}')
        messages.success(request, f'{obj} added.')
        return redirect('directory', kind=kind)
    return render(request, 'directory.html', {'records': model.objects.all(), 'form': form, 'title': title, 'kind': kind, 'section': kind})

@roles('admin', 'sanitation')
def issues(request):
    qs = Issue.objects.filter(task__in=tasks_for(request.user)).select_related('task', 'reported_by').order_by('-created_at')
    return render(request, 'issues.html', {'issues': qs, 'title': 'Reported issues', 'section': 'issues'})

@roles('admin')
def resolve_issue(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    form = ResolveForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            issue = Issue.objects.select_for_update().get(pk=pk)
            if issue.resolved_at: form.add_error(None, 'This issue has already been resolved.')
            else:
                issue.resolution = form.cleaned_data['resolution']
                issue.resolved_at = timezone.now()
                issue.save()
                log(request.user, issue.task.entry, f'{issue.task}: issue resolved')
                messages.success(request, 'Issue resolved.')
                return redirect('issues')
    return render(request, 'form.html', {'form': form, 'title': 'Resolve issue', 'intro': issue.description, 'submit': 'Save resolution', 'section': 'issues'})

@roles('admin', 'hospital')
def reports(request):
    data = {'period': 'daily', 'date': timezone.localdate().isoformat(), **request.GET.dict()}
    form = ReportForm(data, user=request.user)
    rows = []
    start = end = None
    totals = {'generated': 0, 'collected': 0, 'disposed': 0}
    if form.is_valid():
        selected = form.cleaned_data['date']
        start = selected if form.cleaned_data['period'] == 'daily' else selected.replace(day=1)
        end = start + timedelta(days=1) if form.cleaned_data['period'] == 'daily' else (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        entries = entries_for(request.user)
        if form.cleaned_data['hospital']: entries = entries.filter(bin__department__hospital=form.cleaned_data['hospital'])
        for hospital in Hospital.objects.filter(departments__bin__entries__in=entries).distinct():
            he = entries.filter(bin__department__hospital=hospital)
            for cat in WasteCategory.objects.order_by('pk'):
                ce = he.filter(bin__category=cat)
                row = {'hospital': hospital.name, 'category': str(cat),
                    'generated': kg(ce.filter(created_at__gte=day_start(start), created_at__lt=day_start(end))),
                    'collected': kg(ce.filter(collection__collected_at__gte=day_start(start), collection__collected_at__lt=day_start(end))),
                    'disposed': kg(ce.filter(collection__disposal__disposed_at__gte=day_start(start), collection__disposal__disposed_at__lt=day_start(end)))}
                rows.append(row)
                for key in totals: totals[key] += row[key]
        if request.GET.get('format') == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="biotrack-{start}-{form.cleaned_data["period"]}.csv"'
            writer = csv.writer(response)
            writer.writerow(['Period start', 'Period end (exclusive)', 'Hospital', 'Category', 'Generated kg', 'Collected kg', 'Disposed kg'])
            def safe(value):
                text = str(value)
                return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
            for row in rows: writer.writerow([start, end] + [safe(row[k]) for k in ['hospital','category','generated','collected','disposed']])
            return response
    params = request.GET.copy()
    params['format'] = 'csv'
    return render(request, 'reports.html', {'form': form, 'rows': rows, 'totals': totals, 'title': 'Reports', 'section': 'reports', 'export_query': params.urlencode(), 'report_start': start, 'report_end': end - timedelta(days=1) if end else None})
