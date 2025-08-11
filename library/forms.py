from django import forms
from .models import Member, Loan, Reservation, BookCopy, Book
from django.utils import timezone
from datetime import timedelta

class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['full_name', 'email', 'phone', 'address']

class BorrowForm(forms.Form):
    member_id = forms.CharField()
    barcode = forms.CharField()
    days = forms.IntegerField(initial=14, min_value=1)

    def clean(self):
        cleaned = super().clean()
        # additional validations can be added in view
        return cleaned

class ReturnForm(forms.Form):
    barcode = forms.CharField()
    # optionally accept member id
    member_id = forms.CharField(required=False)

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = []


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['full_name', 'email', 'phone', 'address']  # Use actual fields from your model

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control', 'autocomplete': 'off'})
