from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import (
    require_http_methods,
    require_safe,
    require_POST,
)
from django.contrib.auth.decorators import login_required

from accounts.models import Category
from .models import Book, Thread, Comment
from .forms import ThreadForm, CommentForm
from .recommendations import recommend_books
from .utils import (
    generate_image_with_openai,
)


def _filter_books(category_name):
    """카테고리 이름으로 도서를 필터링. 빈 값이면 전체 도서."""
    books = Book.objects.all()
    if category_name:
        books = books.filter(category__name=category_name)
    return books


# Index 페이지
@require_safe
def index(request):
    # ?category= 쿼리가 있으면 JS 없이 접근해도 필터링된 목록을 보여줌
    category_name = request.GET.get("category", "")
    context = {
        "categories": Category.objects.all(),
        "books": _filter_books(category_name),
    }
    return render(request, "books/index.html", context)

# 장르별 필터링
@require_safe
def filter_category(request):
    category_name = request.GET.get("category", "")
    books = _filter_books(category_name)
    data = {
        "books": [
            {
                "id": book.pk,
                "title": book.title,
                "description": book.description,
                "cover": book.cover,
            }
            for book in books
        ]
    }
    return JsonResponse(data)

@require_safe
def detail(request, book_pk):
    book = Book.objects.get(pk=book_pk)
    context = {
        "book": book,
    }
    return render(request, "books/detail.html", context)


@require_POST
def recommendations(request, book_pk):
    book = get_object_or_404(Book.objects.select_related("category"), pk=book_pk)
    books, source = recommend_books(book)
    return JsonResponse({
        "source": source,
        "books": [
            {
                "title": item.title,
                "author": item.author,
                "cover": item.cover,
                "detail_url": reverse("books:detail", args=[item.pk]),
            }
            for item in books
        ],
    })


@login_required
@require_http_methods(["GET", "POST"])
def thread_create(request, book_pk):
    book = Book.objects.get(pk=book_pk)
    if request.method == "POST":
        form = ThreadForm(request.POST, request.FILES)
        if form.is_valid():
            thread = form.save(commit=False)
            thread.book = book
            thread.user = request.user
            thread.save()

            generated_image_path = generate_image_with_openai(thread.title, thread.content, book.title, book.author)
            if generated_image_path:
                thread.cover_img = generated_image_path
                thread.save()
                
            return redirect("books:thread_detail", book.pk, thread.pk)
    else:
        form = ThreadForm()
    context = {
        "form": form,
        "book": book,
    }
    return render(request, "books/thread_create.html", context)


@login_required
@require_safe
def thread_detail(request, book_pk, thread_pk):
    book = Book.objects.get(pk=book_pk)
    thread = Thread.objects.get(pk=thread_pk)
    comment_form = CommentForm()
    context = {
        "book" : book,
        "thread": thread,
        "comment_form" : comment_form,
    }
    return render(request, "books/thread_detail.html", context)



@login_required
@require_http_methods(["GET", "POST"])
def thread_update(request, book_pk, thread_pk):
    book = Book.objects.get(pk=book_pk)
    thread = Thread.objects.get(pk=thread_pk)
    comment_form = CommentForm(request.POST)
    if thread.user == request.user:
        if request.method == "POST":
            form = ThreadForm(request.POST, request.FILES, instance=thread)
            if form.is_valid():
                form.save()  
                return redirect('books:thread_detail', book_pk=book.pk, thread_pk=thread.pk)
        else:
            form = ThreadForm(instance=thread)
    else :
        return redirect('books:index') 
    context = {
        "form": form,
        "book": book,
        "comment_form" : comment_form,
    }
    return render(request, "books/thread_update.html", context)


@login_required
@require_POST
def thread_delete(request, book_pk, thread_pk):
    thread = Thread.objects.get(pk=thread_pk)
    if thread.user == request.user:
        thread.delete()
    return redirect("books:detail", book_pk)


def _login_required_json():
    # 비동기 요청이므로 로그인 페이지로 리다이렉트하지 않고 401 JSON 응답
    return JsonResponse({"error": "로그인이 필요합니다."}, status=401)


# 쓰레드 좋아요 비동기 처리
@require_POST
def likes(request, book_pk, thread_pk):
    if not request.user.is_authenticated:
        return _login_required_json()

    thread = get_object_or_404(Thread, pk=thread_pk, book_id=book_pk)
    if thread.likes.filter(pk=request.user.pk).exists():
        thread.likes.remove(request.user)
        is_liked = False
    else:
        thread.likes.add(request.user)
        is_liked = True

    context = {
        "is_liked": is_liked,
        "likes_count": thread.likes.count(),
    }
    return JsonResponse(context)

# 쓰레드 댓글 비동기 처리
@require_POST
def create_comment(request, book_pk, thread_pk):
    if not request.user.is_authenticated:
        return _login_required_json()

    thread = get_object_or_404(Thread, pk=thread_pk, book_id=book_pk)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    comment = form.save(commit=False)
    comment.thread = thread
    comment.user = request.user
    comment.save()

    context = {
        "id": comment.pk,
        "content": comment.content,
        "username": comment.user.username,
        "profile_url": reverse("accounts:profile", args=[comment.user.username]),
        "delete_url": reverse("books:delete_comment", args=[book_pk, comment.pk]),
    }
    return JsonResponse(context, status=201)

@require_POST
def delete_comment(request, book_pk, comment_pk):
    if not request.user.is_authenticated:
        return _login_required_json()

    comment = get_object_or_404(Comment, pk=comment_pk, thread__book_id=book_pk)
    # 댓글 작성자만 삭제 가능
    if comment.user != request.user:
        return JsonResponse({"error": "본인이 작성한 댓글만 삭제할 수 있습니다."}, status=403)

    comment.delete()
    return JsonResponse({"id": comment_pk})
