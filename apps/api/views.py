"""API endpoints: DRF ViewSets plugged into a router."""

from django.db.models import Count, Q
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Book, Genre, Review
from apps.community.models import ReadingClub
from apps.lending.models import Listing
from apps.notifications.models import Notification

from .permissions import IsOwnerOrModeratorOrReadOnly
from .serializers import BookSerializer, GenreSerializer, ListingSerializer, NotificationSerializer, ReviewSerializer


class BookViewSet(viewsets.ReadOnlyModelViewSet):
    """The catalog as JSON, public. Knows ?search=, ?genre=<slug> and ?ordering=rating."""

    serializer_class = BookSerializer
    permission_classes = (permissions.AllowAny,)

    def get_queryset(self):
        qs = Book.objects.prefetch_related("authors", "genres")
        params = self.request.query_params
        if search := params.get("search", "").strip():
            qs = qs.filter(Q(title__icontains=search) | Q(authors__name__icontains=search)).distinct()
        if genre := params.get("genre"):
            qs = qs.filter(genres__slug=genre)
        if params.get("ordering") == "rating":
            qs = qs.order_by("-average_rating", "-reviews_count")
        return qs

    @action(detail=True, methods=["get"])
    def reviews(self, request, pk=None):
        reviews = self.get_object().reviews.select_related("user")
        page = self.paginate_queryset(reviews)
        return self.get_paginated_response(ReviewSerializer(page, many=True, context={"request": request}).data)


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    """All genres, no pages, there are not that many."""

    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = (permissions.AllowAny,)
    pagination_class = None


class ReviewViewSet(viewsets.ModelViewSet):
    """Review CRUD. Everyone reads, only the author or a moderator edits."""

    queryset = Review.objects.select_related("user", "book")
    serializer_class = ReviewSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrModeratorOrReadOnly)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ListingViewSet(viewsets.ModelViewSet):
    """Listing CRUD. The list shows only free copies, optionally by city."""

    serializer_class = ListingSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrModeratorOrReadOnly)

    def get_queryset(self):
        qs = Listing.objects.select_related("book", "owner")
        if self.action == "list":
            qs = qs.available()
            if city := self.request.query_params.get("city"):
                qs = qs.filter(city__icontains=city)
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class NotificationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """The current user's notifications. The bell in the navbar checks in here."""

    serializer_class = NotificationSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        if self.request.query_params.get("unread"):
            qs = qs.unread()
        return qs

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        self.get_object().mark_read()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"unread": self.get_queryset().unread().count()})


class StatsAPIView(APIView):
    """A few community numbers, for the curious."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        return Response(
            {
                "books": Book.objects.count(),
                "available_listings": Listing.objects.available().count(),
                "clubs": ReadingClub.objects.filter(is_private=False).count(),
                "reviews": Review.objects.count(),
                "top_genres": list(
                    Genre.objects.annotate(total=Count("books")).order_by("-total").values("name", "slug", "total")[:5]
                ),
            }
        )
