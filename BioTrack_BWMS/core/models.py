from django.db import models

class AppUser(models.Model):
    username = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=160)
    role = models.CharField(max_length=40)
    status = models.CharField(max_length=30, default='Active')
    last_active = models.CharField(max_length=60, blank=True, default='Just now')
    password_hash = models.CharField(max_length=255)
    class Meta: db_table = 'users'

class WasteEntry(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    department = models.CharField(max_length=120)
    category = models.CharField(max_length=40)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    time = models.CharField(max_length=10)
    bin = models.CharField(max_length=32)
    status = models.CharField(max_length=40)
    notes = models.TextField(blank=True, default='')
    class Meta: db_table = 'waste_entries'

class Bin(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    department = models.CharField(max_length=120)
    category = models.CharField(max_length=40)
    fill = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=40)
    class Meta: db_table = 'bins'

class CollectionRequest(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    department = models.CharField(max_length=120)
    bin = models.CharField(max_length=32)
    priority = models.CharField(max_length=40)
    date = models.DateField()
    status = models.CharField(max_length=40)
    class Meta: db_table = 'collection_requests'

class Task(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    title = models.CharField(max_length=200)
    department = models.CharField(max_length=120)
    priority = models.CharField(max_length=40)
    assignee = models.CharField(max_length=160)
    status = models.CharField(max_length=40)
    class Meta: db_table = 'tasks'

class AuditLog(models.Model):
    time = models.CharField(max_length=40)
    user = models.CharField(max_length=160)
    action = models.CharField(max_length=200)
    module = models.CharField(max_length=80)
    ref = models.CharField(max_length=80, default='—')
    class Meta:
        db_table = 'audit_log'
        ordering = ['-id']
