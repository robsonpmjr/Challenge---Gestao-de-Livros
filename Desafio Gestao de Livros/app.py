from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Simulação de banco de dados
users = {}
books = {}

# Checar login
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user_email" not in session:
            flash("Você precisa estar logado para acessar essa página.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrap

@app.route("/")
def index():
    return redirect(url_for("login"))

# Registro de usuário
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"].strip()
        confirm = request.form["confirm"].strip()

        if email in users:
            flash("E-mail já cadastrado.", "error")
        elif len(password) < 6:
            flash("Senha deve ter no mínimo 6 caracteres.", "error")
        elif password != confirm:
            flash("Senhas não coincidem.", "error")
        elif not name:
            flash("Nome obrigatório.", "error")
        else:
            users[email] = {
                "name": name,
                "email": email,
                "password": generate_password_hash(password),
            }
            books[email] = []
            flash("Cadastro realizado com sucesso! Faça login.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")

# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"].strip()
        user = users.get(email)
        if not user or not check_password_hash(user["password"], password):
            flash("Conta inexistente ou credenciais inválidas.", "error")
        else:
            session["user_email"] = email
            flash(f"Bem-vindo, {user['name']}!", "success")
            return redirect(url_for("profile"))
    return render_template("login.html")

# Logout
@app.route("/logout")
@login_required
def logout():
    session.pop("user_email")
    flash("Você saiu da conta.", "success")
    return redirect(url_for("login"))

# Perfil
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = users[session["user_email"]]
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        if email != user["email"] and email in users:
            flash("E-mail já existe.", "error")
        elif not name:
            flash("Nome obrigatório.", "error")
        else:
            # Atualiza email caso tenha mudado
            if email != user["email"]:
                books[email] = books.pop(user["email"])
                users[email] = users.pop(user["email"])
                session["user_email"] = email
            user["name"] = name
            user["email"] = email
            flash("Dados atualizados com sucesso!", "success")
    return render_template("profile.html", user=user)

# Excluir conta
@app.route("/delete_account")
@login_required
def delete_account():
    email = session["user_email"]
    users.pop(email, None)
    books.pop(email, None)
    session.pop("user_email")
    flash("Conta excluída com sucesso.", "success")
    return redirect(url_for("register"))

# Listagem de livros
@app.route("/books")
@login_required
def books_list():
    user_books = books[session["user_email"]]
    return render_template("books.html", user_books=user_books)

# Adicionar
@app.route("/books/add", methods=["GET", "POST"])
@login_required
def add_book():
    message = None
    if request.method == "POST":
        title = request.form["title"].strip()
        author = request.form["author"].strip()
        year = request.form["year"].strip()
        genre = request.form["genre"].strip().lower()
        user_email = session["user_email"]
        user_books = books[user_email]

        # Validar
        if not title or len(title) < 2:
            message = "Título inválido."
        elif not author:
            message = "Autor obrigatório."
        elif not year.isdigit() or int(year) > datetime.datetime.now().year:
            message = "Ano inválido."
        elif any(b["title"].lower() == title.lower() and b["author"].lower() == author.lower() for b in user_books):
            message = "Você já cadastrou este livro."
        elif len(user_books) >= 5:
            message = "Limite de 5 livros atingido."
        elif genre == "biografia" and sum(1 for b in user_books if b["genre"]=="biografia") >= 2:
            message = "Limite de 2 biografias atingido."
        elif genre == "ficção científica" and sum(1 for b in user_books if b["genre"]=="ficção científica") >= 3:
            message = "Limite de 3 ficção científica atingido."
        else:
            user_books.append({
                "title": title,
                "author": author,
                "year": year,
                "genre": genre
            })
            flash("Livro cadastrado com sucesso!", "success")
            return redirect(url_for("books_list"))
    return render_template("edit_book.html", book={}, message=message, action="Adicionar")

# Editar
@app.route("/books/edit/<int:book_id>", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    user_email = session["user_email"]
    user_books = books[user_email]
    if book_id >= len(user_books):
        flash("Livro não encontrado.", "error")
        return redirect(url_for("books_list"))
    book = user_books[book_id]
    message = None
    if request.method == "POST":
        title = request.form["title"].strip()
        author = request.form["author"].strip()
        year = request.form["year"].strip()
        genre = request.form["genre"].strip().lower()

        # Validar
        if not title or len(title) < 2:
            message = "Título inválido."
        elif not author:
            message = "Autor obrigatório."
        elif not year.isdigit() or int(year) > datetime.datetime.now().year:
            message = "Ano inválido."
        elif any(i != book_id and b["title"].lower() == title.lower() and b["author"].lower() == author.lower() for i, b in enumerate(user_books)):
            message = "Você já cadastrou este livro."
        elif genre == "biografia" and sum(1 for b in user_books if b["genre"]=="biografia" and b != book) >= 2:
            message = "Limite de 2 biografias atingido."
        elif genre == "ficção científica" and sum(1 for b in user_books if b["genre"]=="ficção científica" and b != book) >= 3:
            message = "Limite de 3 ficção científica atingido."
        else:
            book.update({"title": title, "author": author, "year": year, "genre": genre})
            flash("Livro atualizado com sucesso!", "success")
            return redirect(url_for("books_list"))

    return render_template("edit_book.html", book=book, message=message, action="Atualizar", book_id=book_id)

# Excluir
@app.route("/books/delete/<int:book_id>")
@login_required
def delete_book(book_id):
    user_email = session["user_email"]
    user_books = books[user_email]
    if book_id < len(user_books):
        user_books.pop(book_id)
        flash("Livro excluído com sucesso.", "success")
    else:
        flash("Livro não encontrado.", "error")
    return redirect(url_for("books_list"))

if __name__ == "__main__":
    app.run(debug=True)
