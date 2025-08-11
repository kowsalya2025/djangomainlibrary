from django.urls import path
from . import views

app_name = "library"

urlpatterns = [
    path('', views.BookListView.as_view(), name='book_list'),
    path('book/<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),
    path('member/register/', views.RegisterMemberView.as_view(), name='member_register'),
    path('member/success/', views.member_success, name='member_success'),
    path('borrow/', views.BorrowBookView.as_view(), name='borrow'),
    path('return/', views.ReturnBookView.as_view(), name='return'),
    path('book/<int:pk>/reserve/', views.ReserveBookView.as_view(), name='reserve'),
    path('isbn-lookup/', views.isbn_lookup, name='isbn_lookup'),
]
