from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


class Hospital(models.Model):
    name = models.CharField(max_length=120, unique=True)
    address = models.CharField(max_length=240)
    def __str__(self): return self.name


class Department(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.PROTECT, related_name='departments')
    name = models.CharField(max_length=100)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['hospital', 'name'], name='unique_department')]
    def __str__(self): return f'{self.hospital} / {self.name}'


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin / Supervisor'
        HOSPITAL = 'hospital', 'Hospital Staff'
        SANITATION = 'sanitation', 'Sanitation Staff'
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.HOSPITAL)
    hospital = models.ForeignKey(Hospital, null=True, blank=True, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(role__in=['admin', 'hospital', 'sanitation']), name='three_roles')]
    def clean(self):
        super().clean()
        if self.role == self.Role.HOSPITAL and (not self.hospital_id or not self.department_id):
            raise ValidationError('Hospital staff must belong to a hospital and department.')
        if self.department_id and self.department.hospital_id != self.hospital_id:
            raise ValidationError('Department must belong to the selected hospital.')
    def __str__(self): return self.get_full_name() or self.username


class WasteCategory(models.Model):
    class Code(models.TextChoices):
        YELLOW = 'yellow', 'Yellow'
        RED = 'red', 'Red'
        WHITE = 'white', 'White / translucent'
        BLUE = 'blue', 'Blue'
    code = models.CharField(max_length=6, choices=Code.choices, unique=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(code__in=['yellow','red','white','blue']), name='four_categories')]
    def __str__(self): return self.get_code_display()


class Bin(models.Model):
    code = models.CharField(max_length=32, unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    category = models.ForeignKey(WasteCategory, on_delete=models.PROTECT)
    capacity_kg = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    active = models.BooleanField(default=True)
    @property
    def load_kg(self):
        return self.entries.filter(Q(collection__isnull=True) | Q(collection__status__in=['requested','assigned','in_progress'])).aggregate(s=Sum('weight_kg'))['s'] or Decimal('0')
    @property
    def fill_percent(self): return min(100, round(self.load_kg / self.capacity_kg * 100)) if self.capacity_kg else 0
    def __str__(self): return f'{self.code} · {self.category} · {self.department.name}'


class WasteEntry(models.Model):
    bin = models.ForeignKey(Bin, on_delete=models.PROTECT, related_name='entries')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    notes = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [models.CheckConstraint(condition=Q(weight_kg__gt=0), name='positive_waste_weight')]
    def __str__(self): return f'W{self.pk:04d} · {self.bin.code} · {self.weight_kg} kg'


class CollectionRequest(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'requested', 'Awaiting assignment'
        ASSIGNED = 'assigned', 'Assigned'
        IN_PROGRESS = 'in_progress', 'In progress'
        COLLECTED = 'collected', 'Collected'
        DISPOSED = 'disposed', 'Disposed'
    entry = models.OneToOneField(WasteEntry, on_delete=models.PROTECT, related_name='collection')
    assigned_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='tasks')
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.REQUESTED)
    special = models.BooleanField(default=False)
    instructions = models.TextField(blank=True, max_length=1000)
    due_at = models.DateTimeField()
    requested_at = models.DateTimeField(default=timezone.now)
    collected_at = models.DateTimeField(null=True, blank=True)
    confirmed_bin = models.CharField(max_length=32, blank=True)
    class Meta:
        ordering = ['due_at', 'pk']
    def __str__(self): return f'C{self.pk:04d}'


class DisposalRecord(models.Model):
    collection = models.OneToOneField(CollectionRequest, on_delete=models.PROTECT, related_name='disposal')
    recorded_by = models.ForeignKey(User, on_delete=models.PROTECT)
    facility = models.CharField(max_length=160)
    method = models.CharField(max_length=100)
    reference = models.CharField(max_length=100)
    disposed_at = models.DateTimeField(default=timezone.now)


class Issue(models.Model):
    task = models.ForeignKey(CollectionRequest, on_delete=models.PROTECT, related_name='issues')
    reported_by = models.ForeignKey(User, on_delete=models.PROTECT)
    description = models.TextField(max_length=2000)
    created_at = models.DateTimeField(default=timezone.now)
    resolution = models.TextField(blank=True, max_length=2000)
    resolved_at = models.DateTimeField(null=True, blank=True)


class Activity(models.Model):
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    entry = models.ForeignKey(WasteEntry, null=True, blank=True, on_delete=models.PROTECT)
    text = models.CharField(max_length=240)
    created_at = models.DateTimeField(default=timezone.now)
    class Meta:
        ordering = ['-created_at', '-pk']
