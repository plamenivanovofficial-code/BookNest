from rest_framework import generics, permissions
from apps.catalog.models import Book
from apps.lending.models import Listing
from .serializers import BookSerializer, ListingSerializer


class BookListAPIView(generics.ListAPIView):
    queryset = Book.objects.prefetch_related("authors", "genres").all()
    serializer_class = BookSerializer
    permission_classes = (permissions.AllowAny,)


class BookDetailAPIView(generics.RetrieveAPIView):
    queryset = Book.objects.prefetch_related("authors", "genres").all()
    serializer_class = BookSerializer
    permission_classes = (permissions.AllowAny,)


class ListingListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ListingSerializer

    def get_queryset(self):
        return Listing.objects.filter(status=Listing.Status.AVAILABLE).select_related("book", "owner")

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
