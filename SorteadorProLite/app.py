
from flask import Flask, render_template, request, redirect, jsonify, send_file
import sqlite3, random, csv, io

app = Flask(__name__)
DB="sorteador.db"

def con():
    return sqlite3.connect(DB)

def init():
    c=con()
    c.execute("""CREATE TABLE IF NOT EXISTS participantes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT, telefone TEXT, observacao TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS premios(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS sorteios(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    participante_id INTEGER,
    premio TEXT,
    retirado INTEGER DEFAULT 0)""")
    c.commit(); c.close()

@app.route("/")
def index():
    c=con()
    participantes=c.execute("SELECT * FROM participantes ORDER BY id DESC").fetchall()
    sorteados=c.execute("""SELECT s.id,p.nome,s.premio,s.retirado
                           FROM sorteios s JOIN participantes p ON p.id=s.participante_id""").fetchall()
    total=len(participantes)
    total_s=len(sorteados)
    retirados=sum(x[3] for x in sorteados)
    c.close()
    return render_template("index.html", participantes=participantes,
                           sorteados=sorteados,total=total,total_s=total_s,
                           retirados=retirados,pendentes=total_s-retirados)

@app.route("/add",methods=["POST"])
def add():
    c=con()
    c.execute("INSERT INTO participantes(nome,telefone,observacao) VALUES(?,?,?)",
              (request.form["nome"],request.form["telefone"],request.form.get("observacao","")))
    c.commit(); c.close()
    return redirect("/")

@app.route("/edit/<int:id>",methods=["POST"])
def edit(id):
    c=con()
    c.execute("UPDATE participantes SET nome=?, telefone=?, observacao=? WHERE id=?",
              (request.form["nome"],request.form["telefone"],request.form.get("observacao",""),id))
    c.commit(); c.close()
    return redirect("/")

@app.route("/sortear",methods=["POST"])
def sortear():
    premio=request.form["premio"]
    c=con()
    disp=c.execute("""SELECT * FROM participantes WHERE id NOT IN
                   (SELECT participante_id FROM sorteios)""").fetchall()
    if not disp:
        return jsonify({"erro":"Todos os participantes já foram sorteados."})
    v=random.choice(disp)
    c.execute("INSERT INTO sorteios(participante_id,premio) VALUES(?,?)",(v[0],premio))
    c.commit(); c.close()
    return jsonify({"nome":v[1],"telefone":v[2],"premio":premio})

@app.route("/retirar/<int:id>")
def retirar(id):
    c=con()
    c.execute("UPDATE sorteios SET retirado=1 WHERE id=?",(id,))
    c.commit(); c.close()
    return redirect("/")

@app.route("/exportar")
def exportar():
    c=con()
    dados=c.execute("""SELECT p.nome,p.telefone,s.premio,s.retirado
                       FROM sorteios s JOIN participantes p ON p.id=s.participante_id""").fetchall()
    c.close()
    sio=io.StringIO()
    w=csv.writer(sio)
    w.writerow(["Nome","Telefone","Premio","Retirado"])
    w.writerows(dados)
    mem=io.BytesIO(sio.getvalue().encode("utf-8-sig"))
    return send_file(mem,as_attachment=True,download_name="sorteios.csv")

if __name__=="__main__":
    init()
    app.run()
