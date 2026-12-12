from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.hashers import make_password
from datetime import date
from core.models import AppUser, WasteEntry, Bin, CollectionRequest, Task, AuditLog

class Command(BaseCommand):
    help='Create BioTrack demo users and operational data.'
    @transaction.atomic
    def handle(self,*args,**kwargs):
        if any(model.objects.exists() for model in (AppUser, WasteEntry, Bin, CollectionRequest, Task, AuditLog)):
            self.stdout.write("Existing application data found; demo seed skipped. Data and passwords unchanged.")
            return
        users=[('admin','System Admin','supervisor','admin123','Just now'),('staff','Ward Operator','hospital','staff123','5 min ago'),('sanitation','Collection Team','sanitation','staff123','12 min ago')]
        for username,name,role,password,last in users:
            AppUser.objects.update_or_create(username=username,defaults={'name':name,'role':role,'status':'Active','last_active':last,'password_hash':make_password(password)})
        d=date.today()
        wastes=[('W-1001','Laboratory','Red',12,'09:20','B-104','Collected'),('W-1002','Ward A','Yellow',18,'10:10','B-101','Pending'),('W-1003','ICU','Yellow',24,'08:40','B-105','Pending'),('W-1004','Ward B','Blue',20,'08:10','B-102','Collected'),('W-1005','Operation Theatre','White',6,'07:50','B-103','Collected')]
        for i,dept,cat,q,t,b,s in wastes: WasteEntry.objects.update_or_create(id=i,defaults={'department':dept,'category':cat,'quantity':q,'date':d,'time':t,'bin':b,'status':s})
        bins=[('B-101','Ward A','Yellow',22,'Empty'),('B-102','Ward B','Blue',56,'Half'),('B-103','Operation Theatre','White',61,'Half'),('B-104','Laboratory','Red',96,'Full'),('B-105','ICU','Yellow',84,'High'),('B-106','Emergency','Red',42,'Half')]
        for i,dept,cat,fill,status in bins: Bin.objects.update_or_create(id=i,defaults={'department':dept,'category':cat,'fill':fill,'status':status})
        reqs=[('REQ-001','Laboratory','B-104','Urgent','Pending'),('REQ-002','ICU','B-105','High','Assigned'),('REQ-003','Ward A','B-101','Normal','Pending'),('REQ-004','Ward B','B-102','Normal','Collected')]
        for i,dept,b,priority,status in reqs: CollectionRequest.objects.update_or_create(id=i,defaults={'department':dept,'bin':b,'priority':priority,'date':d,'status':status})
        tasks=[('TSK-101','Collect B-104','Laboratory','Urgent','Collection Team','Open'),('TSK-102','Pickup ICU route','ICU','High','Sanitation Team','In progress'),('TSK-103','Inspect B-102','Ward B','Normal','Collection Team','Open'),('TSK-104','Close OT collection','Operation Theatre','Normal','Sanitation Team','Completed')]
        for i,title,dept,p,a,s in tasks: Task.objects.update_or_create(id=i,defaults={'title':title,'department':dept,'priority':p,'assignee':a,'status':s})
        if not AuditLog.objects.exists():
            AuditLog.objects.bulk_create([AuditLog(time='10:30 AM',user='System Admin',action='Dashboard opened',module='Dashboard',ref='—'),AuditLog(time='10:10 AM',user='Ward Operator',action='Waste entry created',module='Waste',ref='W-1002'),AuditLog(time='09:50 AM',user='Collection Team',action='Request assigned',module='Requests',ref='REQ-002')])
        self.stdout.write(self.style.SUCCESS('BioTrack demo data seeded.'))
