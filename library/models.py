from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.urls import reverse
import uuid
from datetime import timedelta

User = get_user_model()

class Member(models.Model):
    user = models.OneToOneField(User, null=True, blank=True, on_delete=models.SET_NULL)
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    member_id = models.CharField(max_length=20, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.member_id:
            # simple generated ID: LIB + short uuid
            self.member_id = "LIB" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} ({self.member_id})"

class Book(models.Model):
    title = models.CharField(max_length=400)
    authors = models.CharField(max_length=400, blank=True)
    isbn = models.CharField(max_length=20, blank=True, db_index=True)
    publisher = models.CharField(max_length=200, blank=True)
    year = models.CharField(max_length=10, blank=True)
    cover_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def available_copies(self):
        return self.copies.filter(status=BookCopy.STATUS_AVAILABLE).count()

    def __str__(self):
        return f"{self.title} — {self.authors}"

class BookCopy(models.Model):
    STATUS_AVAILABLE = "available"
    STATUS_BORROWED = "borrowed"
    STATUS_RESERVED = "reserved"
    STATUS_LOST = "lost"
    STATUS_CHOICES = [
        (STATUS_AVAILABLE, "Available"),
        (STATUS_BORROWED, "Borrowed"),
        (STATUS_RESERVED, "Reserved"),
        (STATUS_LOST, "Lost"),
    ]

    book = models.ForeignKey(Book, related_name="copies", on_delete=models.CASCADE)
    barcode = models.CharField(max_length=80, unique=True, help_text="Scan or enter barcode")
    accession_number = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.book.title} ({self.barcode})"

class Loan(models.Model):
    book_copy = models.ForeignKey(BookCopy, related_name="loans", on_delete=models.PROTECT)
    member = models.ForeignKey(Member, related_name="loans", on_delete=models.CASCADE)
    borrowed_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    returned_at = models.DateTimeField(null=True, blank=True)
    fine_paid = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        ordering = ['-borrowed_at']

    def is_overdue(self):
        if self.returned_at:
            return self.returned_at.date() > self.due_date
        return timezone.localdate() > self.due_date

    def days_overdue(self):
        if self.returned_at:
            delta = (self.returned_at.date() - self.due_date).days
        else:
            delta = (timezone.localdate() - self.due_date).days
        return max(0, delta)

    def calculate_fine(self, per_day=1.0):
        """Return fine amount (float). per_day default currency units per day."""
        return round(self.days_overdue() * per_day, 2)

    def mark_returned(self, returned_at=None, per_day_fine=1.0):
        if not returned_at:
            returned_at = timezone.now()
        self.returned_at = returned_at
        fine = self.calculate_fine(per_day=per_day_fine)
        self.fine_paid = fine
        # update copy status
        self.book_copy.status = BookCopy.STATUS_AVAILABLE
        self.book_copy.save()
        self.save()
        return fine

    def __str__(self):
        return f"Loan {self.book_copy} to {self.member}"

class Reservation(models.Model):
    book = models.ForeignKey(Book, related_name="reservations", on_delete=models.CASCADE)
    member = models.ForeignKey(Member, related_name="reservations", on_delete=models.CASCADE)
    reserved_at = models.DateTimeField(auto_now_add=True)
    fulfilled = models.BooleanField(default=False)

    class Meta:
        unique_together = ('book', 'member')
        ordering = ['reserved_at']

    def __str__(self):
        return f"Reservation: {self.book} by {self.member}"
