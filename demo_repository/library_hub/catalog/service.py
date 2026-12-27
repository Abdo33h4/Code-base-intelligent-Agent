from ..storage.base import Repository
from .models import Book


class BookRepository(Repository):
    def key_of(self, book):
        return book.isbn


class CatalogService:
    def __init__(self, books):
        self.books = books

    def add_book(self, isbn, title, copies=1):
        return self.books.save(Book(isbn, title, copies, copies))

    def get_book(self, isbn):
        return self.books.find(isbn)

    def take_copy(self, isbn):
        book = self.get_book(isbn)
        if book.available <= 0:
            return False
        book.available -= 1
        return True

    def put_back(self, isbn):
        book = self.books.require(isbn)
        book.available += 1

    def search_title(self, text):
        return [b for b in self.books.all() if text.lower() in b.title.lower()]
