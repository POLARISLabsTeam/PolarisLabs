import json
from datetime import date
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import AppUser, WasteEntry, Bin, CollectionRequest, Task, AuditLog

ROLE_NAMES = {'supervisor': 'Supervisor', 'hospital': 'Hospital Staff', 'sanitation': 'Sanitation Staff'}

def _body(request):
    try: return json.loads(request.body or '{}')
    except Exception: return None

def _state():
    return {
        'waste': [{'id':x.id,'department':x.department,'category':x.category,'quantity':float(x.quantity),'date':x.date.isoformat(),'time':x.time,'bin':x.bin,'status':x.status,'notes':x.notes} for x in WasteEntry.objects.all().order_by('-id')],
        'bins': [{'id':x.id,'department':x.department,'category':x.category,'fill':x.fill,'status':x.status} for x in Bin.objects.all().order_by('id')],
        'requests': [{'id':x.id,'department':x.department,'bin':x.bin,'priority':x.priority,'date':x.date.isoformat(),'status':x.status} for x in CollectionRequest.objects.all().order_by('-id')],
        'tasks': [{'id':x.id,'title':x.title,'department':x.department,'priority':x.priority,'assignee':x.assignee,'status':x.status} for x in Task.objects.all().order_by('-id')],
        'users': [{'username':x.username,'name':x.name,'role':ROLE_NAMES.get(x.role,x.role),'role_code':x.role,'status':x.status,'last':x.last_active} for x in AppUser.objects.all().order_by('-id')],
        'audit': [{'time':x.time,'user':x.user,'action':x.action,'module':x.module,'ref':x.ref} for x in AuditLog.objects.all()[:100]],
    }

@require_http_methods(['GET'])
def health(request):
    from django.db import connection
    try:
        connection.ensure_connection(); db_ok=True
    except Exception: db_ok=False
    return JsonResponse({'ok':db_ok,'service':'BioTrack Pro Django API','database':connection.vendor,'engine':'Django ORM'})

@require_http_methods(['GET'])
def state(request): return JsonResponse(_state())

@require_http_methods(['GET'])
def summary(request):
    from django.db.models import Sum, Count
    total = WasteEntry.objects.filter(date=date.today()).aggregate(v=Sum('quantity'))['v'] or 0
    return JsonResponse({'totalWasteToday': float(total), 'fullBins': Bin.objects.filter(fill__gte=85).count(), 'pendingRequests': CollectionRequest.objects.exclude(status='Collected').count(), 'completedTasks': Task.objects.filter(status='Completed').count()})

@csrf_exempt
@require_http_methods(['POST'])
def login_api(request):
    body=_body(request)
    if body is None: return JsonResponse({'error':'Invalid JSON'}, status=400)
    username=body.get('username','').strip(); password=body.get('password',''); role=body.get('role')
    try: user=AppUser.objects.get(username=username)
    except AppUser.DoesNotExist: return JsonResponse({'error':'Invalid credentials.'}, status=401)
    if user.status!='Active' or not check_password(password,user.password_hash): return JsonResponse({'error':'Invalid credentials.'}, status=401)
    if role and user.role != role: return JsonResponse({'error':'Selected role does not match this account.'}, status=403)
    user.last_active='Just now'; user.save(update_fields=['last_active'])
    return JsonResponse({'ok':True,'user':{'username':user.username,'name':user.name,'role':user.role}})

@csrf_exempt
@require_http_methods(['POST'])
def audit_api(request):
    body=_body(request)
    if body is None: return JsonResponse({'error':'Invalid JSON'}, status=400)
    AuditLog.objects.create(time=body.get('time',''),user=body.get('user','System'),action=body.get('action','Action'),module=body.get('module','System'),ref=body.get('ref','—'))
    return JsonResponse({'ok':True}, status=201)

@csrf_exempt
@require_http_methods(['POST'])
def sync_api(request):
    body=_body(request)
    if body is None: return JsonResponse({'error':'Invalid JSON'}, status=400)
    try:
        with transaction.atomic():
            if 'waste' in body:
                WasteEntry.objects.all().delete()
                for x in body['waste']:
                    WasteEntry.objects.create(id=x['id'],department=x.get('department',''),category=x.get('category',''),quantity=x.get('quantity',0),date=x.get('date'),time=x.get('time',''),bin=x.get('bin',''),status=x.get('status','Pending'),notes=x.get('notes',''))
            if 'bins' in body:
                Bin.objects.all().delete()
                for x in body['bins']: Bin.objects.create(id=x['id'],department=x.get('department',''),category=x.get('category',''),fill=int(x.get('fill',0)),status=x.get('status','Empty'))
            if 'requests' in body:
                CollectionRequest.objects.all().delete()
                for x in body['requests']: CollectionRequest.objects.create(id=x['id'],department=x.get('department',''),bin=x.get('bin',''),priority=x.get('priority','Normal'),date=x.get('date'),status=x.get('status','Pending'))
            if 'tasks' in body:
                Task.objects.all().delete()
                for x in body['tasks']: Task.objects.create(id=x['id'],title=x.get('title',''),department=x.get('department',''),priority=x.get('priority','Normal'),assignee=x.get('assignee',''),status=x.get('status','Open'))
            if 'users' in body:
                for x in body['users']:
                    username=x.get('username') or 'user_'+x.get('name','user').lower().replace(' ','_')[:40]
                    role=x.get('role_code') or {'Supervisor':'supervisor','Hospital Staff':'hospital','Sanitation Staff':'sanitation'}.get(x.get('role'),'hospital')
                    obj,created=AppUser.objects.get_or_create(username=username,defaults={'name':x.get('name','User'),'role':role,'password_hash':make_password('changeme')})
                    obj.name=x.get('name',obj.name); obj.role=role; obj.status=x.get('status','Active'); obj.last_active=x.get('last','Just now'); obj.save()
            if 'audit' in body:
                AuditLog.objects.all().delete()
                AuditLog.objects.bulk_create([AuditLog(time=x.get('time',''),user=x.get('user','System'),action=x.get('action','Action'),module=x.get('module','System'),ref=x.get('ref','—')) for x in body['audit']])
        return JsonResponse({'ok':True,'state':_state()})
    except Exception as exc:
        return JsonResponse({'error':str(exc)}, status=400)
