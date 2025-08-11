from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, DetailView, CreateView
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse_lazy
from django.utils import timezone
from .models import Book, BookCopy, Member, Loan, Reservation
from .forms import MemberForm, BorrowForm, ReturnForm, ReservationForm
from datetime import timedelta
import requests

PER_DAY_FINE = 1.0  # currency units per day

class BookListView(ListView):
    model = Book
    template_name = "library/book_list.html"
    paginate_by = 20

class BookDetailView(DetailView):
    model = Book
    template_name = "library/book_detail.html"

class RegisterMemberView(CreateView):
    model = Member
    form_class = MemberForm
    template_name = "library/register_member.html"
    success_url = reverse_lazy('library:member_success')

def member_success(request):
    return render(request, "library/member_success.html")

class BorrowBookView(View):
    def get(self, request):
        form = BorrowForm()
        return render(request, "library/borrow.html", {"form": form})

    def post(self, request):
        form = BorrowForm(request.POST)
        if not form.is_valid():
            return render(request, "library/borrow.html", {"form": form})
        member_id = form.cleaned_data['member_id']
        barcode = form.cleaned_data['barcode']
        days = form.cleaned_data['days']
        member = get_object_or_404(Member, member_id=member_id)
        try:
            copy = BookCopy.objects.get(barcode=barcode)
        except BookCopy.DoesNotExist:
            form.add_error('barcode', 'Barcode not found.')
            return render(request, "library/borrow.html", {"form": form})
        if copy.status != BookCopy.STATUS_AVAILABLE:
            form.add_error('barcode', 'This copy is not available.')
            return render(request, "library/borrow.html", {"form": form})
        due_date = timezone.localdate() + timedelta(days=days)
        loan = Loan.objects.create(book_copy=copy, member=member, due_date=due_date)
        copy.status = BookCopy.STATUS_BORROWED
        copy.save()
        return render(request, "library/borrow_success.html", {"loan": loan})

class ReturnBookView(View):
    def get(self, request):
        form = ReturnForm()
        return render(request, "library/return.html", {"form": form})

    def post(self, request):
        form = ReturnForm(request.POST)
        if not form.is_valid():
            return render(request, "library/return.html", {"form": form})
        barcode = form.cleaned_data['barcode']
        try:
            copy = BookCopy.objects.get(barcode=barcode)
        except BookCopy.DoesNotExist:
            form.add_error('barcode', 'Barcode not found')
            return render(request, "library/return.html", {"form": form})
        # find active loan
        loan = copy.loans.filter(returned_at__isnull=True).first()
        if not loan:
            form.add_error('barcode', 'No active loan found for this copy')
            return render(request, "library/return.html", {"form": form})
        fine = loan.mark_returned(per_day_fine=PER_DAY_FINE)
        return render(request, "library/return_success.html", {"loan": loan, "fine": fine})

class ReserveBookView(View):
    def post(self, request, pk):
        book = get_object_or_404(Book, pk=pk)
        # Assume member is passed as POST member_id
        member_id = request.POST.get('member_id')
        if not member_id:
            return HttpResponseBadRequest("member_id required")
        member = get_object_or_404(Member, member_id=member_id)
        reservation, created = Reservation.objects.get_or_create(book=book, member=member)
        return JsonResponse({"reserved": True, "reservation_id": reservation.id})

# Simple ISBN lookup (Open Library example)
def isbn_lookup(request):
    isbn = request.GET.get('isbn')
    if not isbn:
        return JsonResponse({"error": "isbn required"}, status=400)
    # Using OpenLibrary API - change to preferred ISBN provider if you want
    url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}&format=json&jscmd=data"
    try:
        r = requests.get(url, timeout=5)
        data = r.json()
    except Exception as e:
        return JsonResponse({"error": "external lookup failed", "details": str(e)}, status=500)
    key = f"ISBN:{isbn}"
    if key not in data:
        return JsonResponse({"found": False})
    info = data[key]
    result = {
        "title": info.get("title"),
        "authors": ", ".join([a.get("name") for a in info.get("authors", [])]) if info.get("authors") else "",
        "cover": info.get("cover", {}).get("large") or info.get("cover", {}).get("medium"),
        "publish_date": info.get("publish_date"),
    }
    return JsonResponse({"found": True, "data": result})

