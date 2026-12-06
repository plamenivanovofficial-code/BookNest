from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.urls import reverse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import Book, Review
from .forms import BookForm, ReviewForm


class BookListView(ListView):
    model = Book
    template_name = "catalog/book_list.html"
    context_object_name = "books"
    paginate_by = 12

    def get_queryset(self):
        qs = Book.objects.prefetch_related("authors", "genres")
        query = self.request.GET.get("q", "").strip()
        genre = self.request.GET.get("genre", "").strip()
        ordering = self.request.GET.get("sort", "title")
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(authors__name__icontains=query) | Q(isbn__icontains=query)).distinct()
        if genre:
            qs = qs.filter(genres__id=genre)
        if ordering in {"title", "-created_at", "published_year", "-published_year"}:
            qs = qs.order_by(ordering)
        return qs


class BookDetailView(DetailView):
    model = Book
    template_name = "catalog/book_detail.html"
    context_object_name = "book"

    def get_queryset(self):
        return Book.objects.prefetch_related("authors", "genres").select_related("added_by")


class BookCreateView(LoginRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"

    def form_valid(self, form):
        form.instance.added_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.object.pk})


class BookOwnerMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.get_object().added_by_id == self.request.user.id or self.request.user.is_staff


class BookUpdateView(BookOwnerMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"

    def get_success_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.object.pk})


class BookDeleteView(BookOwnerMixin, DeleteView):
    model = Book
    template_name = "catalog/book_confirm_delete.html"
    success_url = "/catalog/"


class ReviewCreateView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "catalog/review_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.book = Book.objects.get(pk=kwargs["book_pk"])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.book = self.book
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.book.pk})


class ReviewUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Review
    form_class = ReviewForm
    template_name = "catalog/review_form.html"

    def test_func(self):
        return self.get_object().user_id == self.request.user.id or self.request.user.is_staff

    def get_success_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.object.book_id})


class ReviewDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Review
    template_name = "catalog/review_confirm_delete.html"

    def test_func(self):
        return self.get_object().user_id == self.request.user.id or self.request.user.is_staff

    def get_success_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.object.book_id})
