from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Bin, CollectionRequest, Department, DisposalRecord, Hospital, Issue, User, WasteEntry

class WasteForm(forms.ModelForm):
    class Meta:
        model = WasteEntry
        fields = ['bin', 'weight_kg', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['bin'].queryset = Bin.objects.filter(active=True, department=user.department, department__hospital=user.hospital)
        self.fields['weight_kg'].label = 'Weight (kg)'

class RequestForm(forms.ModelForm):
    class Meta:
        model = CollectionRequest
        fields = ['entry', 'due_at', 'special', 'instructions']
        widgets = {'due_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}), 'instructions': forms.Textarea(attrs={'rows': 3})}
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['entry'].queryset = WasteEntry.objects.filter(bin__department=user.department, bin__department__hospital=user.hospital, collection__isnull=True)
        self.fields['special'].label = 'Special collection / priority handling'
        self.fields['due_at'].initial = timezone.localtime().replace(second=0, microsecond=0) + timezone.timedelta(hours=2)
    def clean_due_at(self):
        value = self.cleaned_data['due_at']
        if value < timezone.now(): raise ValidationError('Choose a future collection time.')
        return value
    def clean(self):
        data = super().clean()
        if data.get('special') and not data.get('instructions'):
            self.add_error('instructions', 'Explain the special collection requirements.')
        return data

class AssignForm(forms.Form):
    assigned_to = forms.ModelChoiceField(queryset=User.objects.filter(role=User.Role.SANITATION, is_active=True), label='Sanitation staff')

class ConfirmForm(forms.Form):
    bin_code = forms.CharField(max_length=32, label='Confirm bin code', help_text='Scan the bin QR label with your device or enter the printed code.')

class DisposalForm(forms.ModelForm):
    class Meta:
        model = DisposalRecord
        fields = ['facility', 'method', 'reference']
        labels = {'reference': 'Disposal certificate / manifest reference', 'method': 'Treatment / disposal method'}

class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ['description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

class ResolveForm(forms.Form):
    resolution = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows': 3}))

class HospitalForm(forms.ModelForm):
    class Meta:
        model = Hospital
        fields = ['name', 'address']

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['hospital', 'name']

class BinForm(forms.ModelForm):
    class Meta:
        model = Bin
        fields = ['code', 'department', 'category', 'capacity_kg', 'active']

class StaffForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'last_name', 'role', 'hospital', 'department']

class ReportForm(forms.Form):
    hospital = forms.ModelChoiceField(queryset=Hospital.objects.all(), required=False, empty_label='All hospitals')
    period = forms.ChoiceField(choices=[('daily', 'Daily'), ('monthly', 'Monthly')])
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        if user.role == User.Role.HOSPITAL:
            self.fields['hospital'].queryset = Hospital.objects.filter(pk=user.hospital_id)
            self.fields['hospital'].initial = user.hospital
