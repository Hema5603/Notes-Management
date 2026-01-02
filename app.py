from flask import *
from db import getConnection
from werkzeug.utils import secure_filename
import os, random
from flask_bcrypt import Bcrypt
from config import *

app = Flask(__name__)
app.secret_key = SECRET_KEY
bcrypt = Bcrypt(app)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ------------- Allowed File ------------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED_EXTENSIONS


# ================= REGISTER ====================
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form["name"]
        email=request.form["email"]
        phone=request.form["phone"]
        age=request.form["age"]
        password=bcrypt.generate_password_hash(request.form["password"])

        con=getConnection()
        cur=con.cursor()
        cur.execute("INSERT INTO users(name,email,phone,age,password) VALUES(%s,%s,%s,%s,%s)",
                    (name,email,phone,age,password))
        con.commit()
        flash("Registered Successfully","success")
        return redirect("/login")
    return render_template("register.html")


# ================= LOGIN ====================
@app.route("/", methods=["GET","POST"])
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form["email"]
        password=request.form["password"]

        con=getConnection()
        cur=con.cursor()
        cur.execute("SELECT id,password FROM users WHERE email=%s",(email,))
        user=cur.fetchone()

        if user and bcrypt.check_password_hash(user[1],password):
            session["user"]=user[0]
            return redirect("/dashboard")

        flash("Invalid Credentials","danger")
    return render_template("login.html")


# ================= FORGOT ====================
@app.route("/forgot", methods=["GET","POST"])
def forgot():
    if request.method=="POST":
        email=request.form["email"]
        otp=str(random.randint(1111,9999))

        con=getConnection()
        cur=con.cursor()
        cur.execute("UPDATE users SET otp=%s WHERE email=%s",(otp,email))
        con.commit()

        session["reset_email"]=email
        flash(f"Your OTP is {otp} (temporary visible for demo)", "info")
        return redirect("/otp_verify")
    return render_template("forgot.html")


# ================= OTP VERIFY ====================
@app.route("/otp_verify",methods=["GET","POST"])
def otp_verify():
    if request.method=="POST":
        otp=request.form["otp"]
        email=session.get("reset_email")

        con=getConnection()
        cur=con.cursor()
        cur.execute("SELECT otp FROM users WHERE email=%s",(email,))
        dbotp=cur.fetchone()

        if dbotp and dbotp[0]==otp:
            return redirect("/reset_password")

        flash("Invalid OTP","danger")
    return render_template("otp_verify.html")


# ================= RESET PASSWORD ====================
@app.route("/reset_password",methods=["GET","POST"])
def reset_password():
    if request.method=="POST":
        password=bcrypt.generate_password_hash(request.form["password"])
        email=session.get("reset_email")

        con=getConnection()
        cur=con.cursor()
        cur.execute("UPDATE users SET password=%s WHERE email=%s",(password,email))
        con.commit()
        flash("Password Reset Successfully","success")
        return redirect("/login")

    return render_template("reset_password.html")


# ================= DASHBOARD ====================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    
    uid=session["user"]
    search=request.args.get("search")

    con=getConnection()
    cur=con.cursor()

    if search:
        cur.execute("SELECT * FROM notes WHERE user_id=%s AND deleted=0 AND (title LIKE %s OR content LIKE %s) ORDER BY pinned DESC, priority DESC",
                    (uid,"%"+search+"%","%"+search+"%"))
    else:
        cur.execute("SELECT * FROM notes WHERE user_id=%s AND deleted=0 ORDER BY pinned DESC, priority DESC",
                    (uid,))
    
    notes=cur.fetchall()
    return render_template("dashboard.html",notes=notes)


# ================= CREATE NOTE ====================
@app.route("/create",methods=["GET","POST"])
def create():
    if "user" not in session:
        return redirect("/login")

    if request.method=="POST":
        title=request.form["title"]
        content=request.form["content"]
        category=request.form["category"]
        priority=request.form["priority"]
        uid=session["user"]
        image=None

        if "image" in request.files:
            file=request.files["image"]
            if file and allowed_file(file.filename):
                filename=secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"],filename))
                image=filename

        con=getConnection()
        cur=con.cursor()
        cur.execute("""
            INSERT INTO notes(user_id,title,content,image,category,priority)
            VALUES(%s,%s,%s,%s,%s,%s)
        """,(uid,title,content,image,category,priority))
        con.commit()

        return redirect("/dashboard")

    return render_template("create_note.html")


# ================= EDIT NOTE ====================
@app.route("/edit/<id>",methods=["GET","POST"])
def edit(id):
    if "user" not in session:
        return redirect("/login")

    con=getConnection()
    cur=con.cursor()
    cur.execute("SELECT * FROM notes WHERE id=%s",(id,))
    note=cur.fetchone()

    if request.method=="POST":
        title=request.form["title"]
        content=request.form["content"]
        category=request.form["category"]
        priority=request.form["priority"]

        cur.execute("""
            UPDATE notes SET title=%s,content=%s,category=%s,priority=%s 
            WHERE id=%s
        """,(title,content,category,priority,id))
        con.commit()
        return redirect("/dashboard")

    return render_template("edit_note.html",note=note)


# ================= SOFT DELETE (Move to Trash) ====================
@app.route("/delete/<id>")
def delete(id):
    con=getConnection()
    cur=con.cursor()
    cur.execute("UPDATE notes SET deleted=1 WHERE id=%s",(id,))
    con.commit()
    return redirect("/dashboard")


# ================= TRASH PAGE ====================
@app.route("/trash")
def trash():
    uid=session["user"]
    con=getConnection()
    cur=con.cursor()
    cur.execute("SELECT * FROM notes WHERE user_id=%s AND deleted=1",(uid,))
    notes=cur.fetchall()
    return render_template("trash.html",notes=notes)


# ================= RESTORE ====================
@app.route("/restore/<id>")
def restore(id):
    con=getConnection()
    cur=con.cursor()
    cur.execute("UPDATE notes SET deleted=0 WHERE id=%s",(id,))
    con.commit()
    return redirect("/trash")


# ================= PERMANENT DELETE ====================
@app.route("/permanent_delete/<id>")
def permanent_delete(id):
    con=getConnection()
    cur=con.cursor()
    cur.execute("DELETE FROM notes WHERE id=%s",(id,))
    con.commit()
    return redirect("/trash")


# ================= PIN NOTE ====================
@app.route("/pin/<id>")
def pin(id):
    con=getConnection()
    cur=con.cursor()
    cur.execute("UPDATE notes SET pinned=NOT pinned WHERE id=%s",(id,))
    con.commit()
    return redirect("/dashboard")


# ================= PROFILE ====================
@app.route("/profile",methods=["GET","POST"])
def profile():
    if "user" not in session:
        return redirect("/login")
    
    uid=session["user"]
    con=getConnection()
    cur=con.cursor()

    if request.method=="POST":
        name=request.form["name"]
        phone=request.form["phone"]
        age=request.form["age"]
        image=None

        if "image" in request.files:
            file=request.files["image"]
            if file and allowed_file(file.filename):
                filename=secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"],filename))
                image=filename

        if image:
            cur.execute("UPDATE users SET name=%s,phone=%s,age=%s,profile_image=%s WHERE id=%s",
                        (name,phone,age,image,uid))
        else:
            cur.execute("UPDATE users SET name=%s,phone=%s,age=%s WHERE id=%s",
                        (name,phone,age,uid))

        con.commit()
        flash("Profile Updated","success")
        return redirect("/profile")

    cur.execute("SELECT * FROM users WHERE id=%s",(uid,))
    user=cur.fetchone()
    return render_template("profile.html",user=user)


# ================= LOGOUT ====================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


app.run(debug=True)
