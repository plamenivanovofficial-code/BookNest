"""Catalog views: browsing, book and review CRUD, and the personal shelf."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin

from .forms import BookForm, BookSearchForm, ReviewForm, ShelfItemForm
from .models import Author, Book, Review, ShelfItem


class BookListView(ListView):
    """The public catalog: search, genre, only-available and sorting."""

    template_name = "catalog/book_list.html"
    context_object_name = "books"
    paginate_by = 12

    def get_queryset(self):
        qs = Book.objects.with_relations()
        self.search_form = BookSearchForm(self.request.GET or None)
        if not self.search_form.is_valid():
            return qs
        data = self.search_form.cleaned_data
        if data["q"]:
            q = data["q"]
            qs = qs.filter(Q(title__icontains=q) | Q(authors__name__icontains=q) | Q(isbn__icontains=q)).distinct()
        if data["genre"]:
            qs = qs.filter(genres=data["genre"])
        if data["available"]:
            qs = qs.available_for_lending()
        if data["sort"]:
            qs = qs.order_by(data["sort"], "title")
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = self.search_form
        return context


class TopRatedBooksView(ListView):
    """The ranking, sorted by the rating Celery keeps fresh."""

    template_name = "catalog/top_rated.html"
    context_object_name = "books"

    def get_queryset(self):
        return Book.objects.with_relations().top_rated()[:20]


class BookDetailView(DetailView):
    """The book page: reviews, free copies and the shelf buttons."""

    template_name = "catalog/book_detail.html"
    context_object_name = "book"

    def get_queryset(self):
        return Book.objects.with_relations()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book, user = self.object, self.request.user
        context["reviews"] = book.reviews.select_related("user", "user__profile")
        context["available_listings"] = book.listings.filter(status="available").select_related("owner")
        if user.is_authenticated:
            context["user_review"] = book.reviews.filter(user=user).first()
            shelf_item = ShelfItem.objects.filter(user=user, book=book).first()
            context["shelf_item"] = shelf_item
            context["shelf_form"] = ShelfItemForm(instance=shelf_item)
            context["can_manage"] = book.can_be_managed_by(user)
        return context


class BookCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """Any logged-in reader can add a book and becomes its owner."""

    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"
    success_message = "„%(title)s“ е добавена в каталога."

    def form_valid(self, form):
        form.instance.added_by = self.request.user
        return super().form_valid(form)


class BookUpdateView(OwnerOrModeratorRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit a book: owner or librarian only."""

    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"
    success_message = "Промените са запазени."


class BookDeleteView(OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Delete a book, but first an "are you sure?" page. Owner or librarian only."""

    model = Book
    template_name = "catalog/book_confirm_delete.html"
    success_url = reverse_lazy("catalog:book_list")
    success_message = "Книгата е изтрита."


class AuthorListView(ListView):
    """Authors sorted by how many books they have here."""

    template_name = "catalog/author_list.html"
    context_object_name = "authors"
    paginate_by = 24

    def get_queryset(self):
        return Author.objects.annotate(book_total=Count("books")).order_by("-book_total", "name")


class AuthorDetailView(DetailView):
    """Author page with all their books."""

    model = Author
    template_name = "catalog/author_detail.html"
    context_object_name = "author"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["books"] = self.object.books.prefetch_related("authors", "genres")
        return context


class ReviewCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """Write a review. Already have one? You get sent to edit it, no second one."""

    model = Review
    form_class = ReviewForm
    template_name = "catalog/review_form.html"
    success_message = "Благодарим за отзива!"

    def dispatch(self, request, *args, **kwargs):
        self.book = get_object_or_404(Book, pk=kwargs["book_pk"])
        if request.user.is_authenticated:
            existing = Review.objects.filter(book=self.book, user=request.user).first()
            if existing:
                messages.info(request, "Вече имаш отзив за тази книга. Можеш да го редактираш.")
                return redirect("catalog:review_update", pk=existing.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "book": self.book}

    def form_valid(self, form):
        form.instance.book = self.book
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return self.book.get_absolute_url()


class ReviewUpdateView(OwnerOrModeratorRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit a review: the author or a librarian."""

    model = Review
    form_class = ReviewForm
    template_name = "catalog/review_form.html"
    success_message = "Отзивът е обновен."

    def get_success_url(self):
        return self.object.book.get_absolute_url()


class ReviewDeleteView(OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Delete a review after confirming: the author or a librarian."""

    model = Review
    template_name = "catalog/review_confirm_delete.html"
    success_message = "Отзивът е изтрит."

    def get_success_url(self):
        return self.object.book.get_absolute_url()


class MyShelfView(LoginRequiredMixin, ListView):
    """My shelf, filtered by status, plus how far I am from my goal."""

    template_name = "catalog/my_shelf.html"
    context_object_name = "items"

    def get_queryset(self):
        qs = ShelfItem.objects.filter(user=self.request.user).select_related("book").prefetch_related("book__authors")
        status = self.request.GET.get("status")
        if status in ShelfItem.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        from django.utils import timezone

        context = super().get_context_data(**kwargs)
        user = self.request.user
        read_this_year = user.shelf_items.filter(
            status=ShelfItem.Status.READ, finished_on__year=timezone.localdate().year
        ).count()
        context.update(
            statuses=ShelfItem.Status.choices,
            current_status=self.request.GET.get("status", ""),
            read_this_year=read_this_year,
            goal_percent=min(100, round(read_this_year * 100 / user.reading_goal)) if user.reading_goal else 0,
        )
        return context


class ShelfUpdateView(LoginRequiredMixin, View):
    """Puts a book on the shelf or changes its status. POST only."""

    def post(self, request, book_pk):
        book = get_object_or_404(Book, pk=book_pk)
        item = ShelfItem.objects.filter(user=request.user, book=book).first()
        form = ShelfItemForm(request.POST, instance=item)
        if form.is_valid():
            form.instance.user, form.instance.book = request.user, book
            form.save()
            messages.success(request, f"„{book}“: {form.instance.get_status_display().lower()}.")
        else:
            messages.error(request, "Невалиден статус.")
        return redirect(book.get_absolute_url())


class ShelfRemoveView(LoginRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Takes a book off the shelf. Queryset is only yours, so other people's shelves are safe."""

    template_name = "catalog/shelf_confirm_delete.html"
    success_url = reverse_lazy("catalog:my_shelf")
    success_message = "Книгата е махната от рафта."

    def get_queryset(self):
        return ShelfItem.objects.filter(user=self.request.user).select_related("book")
