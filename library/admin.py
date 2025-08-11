from django.contrib import admin
from .models import Member, Book, BookCopy, Loan, Reservation

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("full_name", "member_id", "email", "created_at")
    search_fields = ("full_name", "member_id", "email")

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "authors", "isbn", "available_copies")
    search_fields = ("title", "authors", "isbn")

@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ("book", "barcode", "status", "added_at")
    list_filter = ("status",)

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("book_copy", "member", "borrowed_at", "due_date", "returned_at", "fine_paid")

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("book", "member", "reserved_at", "fulfilled")

