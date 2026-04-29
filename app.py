from flask import Flask, render_template, request, redirect
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LinearRegression
import numpy as np
import sqlite3
import os

# Chemin intelligent selon l'environnement
if os.path.exists('/data'):
    DB_PATH = '/data/etudiants.db'
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), 'etudiants.db')
    
app = Flask(__name__)

# --- Base de données ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS etudiants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT,
        age INTEGER,
        filiere TEXT,
        heures_travail REAL,
        moyenne REAL
    )''')
    conn.commit()
    conn.close()
# --- PAGE 1 : Accueil + Formulaire ---
@app.route('/', methods=['GET', 'POST'])
def index():
    message = ''
    if request.method == 'POST':
        nom = request.form['nom']
        age = int(request.form['age'])
        filiere = request.form['filiere']
        heures = float(request.form['heures_travail'])
        moyenne = float(request.form['moyenne'])

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO etudiants (nom, age, filiere, heures_travail, moyenne) VALUES (?,?,?,?,?)",
                  (nom, age, filiere, heures, moyenne))
        conn.commit()
        conn.close()
        message = f"✅ Données de {nom} enregistrées avec succès !"

    return render_template('index.html', message=message)

# --- PAGE 2 : Tableau des enregistrements ---
@app.route('/donnees')
def donnees():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM etudiants", conn)
    conn.close()
    etudiants = df.to_dict(orient='records')
    total = len(df)
    return render_template('donnees.html', etudiants=etudiants, total=total)
    
@app.route('/supprimer/<int:id>')
def supprimer(id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM etudiants WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect('/donnees')

# --- PAGE 3 : Analyse descriptive ---
@app.route('/analyse')
def analyse():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM etudiants", conn)
    conn.close()

    if df.empty:
        return render_template('analyse.html', vide=True)

    # Statistiques
    moyenne_generale = round(df['moyenne'].mean(), 2)
    ecart_type = round(df['moyenne'].std(), 2)
    variance = round(df['moyenne'].var(), 2)
    moyenne_heures = round(df['heures_travail'].mean(), 2)
    note_min = round(df['moyenne'].min(), 2)
    note_max = round(df['moyenne'].max(), 2)

    # Tableau descriptif
    stats = df[['age', 'heures_travail', 'moyenne']].describe().round(2).to_html(classes='tableau')

    # Régression
    X = df[['heures_travail']].values
    y = df['moyenne'].values
    reg = LinearRegression().fit(X, y)
    a = round(reg.coef_[0], 3)
    b = round(reg.intercept_, 3)
    r2 = round(reg.score(X, y), 3)
    equation = f"y = {a}x + {b}"

    # Interprétation automatique
    if a > 0:
        sens = "positive"
        interpretation_reg = f"Pour chaque heure de travail supplémentaire par semaine, la moyenne augmente de {a} points."
    else:
        sens = "négative"
        interpretation_reg = f"Curieusement, la relation est négative : plus l'étudiant travaille, plus sa moyenne baisse de {abs(a)} points."

    if r2 > 0.7:
        force = "forte"
    elif r2 > 0.4:
        force = "modérée"
    else:
        force = "faible"

    interpretation_r2 = f"Le coefficient R² = {r2} indique une relation {force} entre les heures de travail et la moyenne."

    stats_resume = {
        'moyenne': moyenne_generale,
        'ecart_type': ecart_type,
        'variance': variance,
        'moyenne_heures': moyenne_heures,
        'note_min': note_min,
        'note_max': note_max
    }

    return render_template('analyse.html',
                           stats=stats,
                           equation=equation,
                           r2=r2,
                           stats_resume=stats_resume,
                           interpretation_reg=interpretation_reg,
                           interpretation_r2=interpretation_r2,
                           vide=False)

# --- PAGE 4 : Tous les graphiques ---
@app.route('/graphiques')
def graphiques():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM etudiants", conn)
    conn.close()
    import time
    timestamp = int(time.time())

    if df.empty:
        return render_template('graphiques.html', vide=False, timestamp=timestamp)

    # Graphique 1 : Histogramme
    plt.figure(figsize=(7, 4))
    sns.histplot(df['moyenne'], bins=10, color='#00b4d8', kde=True)
    plt.title('Distribution des moyennes', color='white')
    plt.xlabel('Moyenne', color='white')
    plt.ylabel('Fréquence', color='white')
    plt.gca().set_facecolor('#1e1e2e')
    plt.gcf().set_facecolor('#1e1e2e')
    plt.tick_params(colors='white')
    plt.tight_layout()
    plt.savefig('static/histogramme.png')
    plt.close()

    # Graphique 2 : Nuage de points
    plt.figure(figsize=(7, 4))
    plt.scatter(df['heures_travail'], df['moyenne'], color='#f72585', s=80)
    plt.title('Heures de travail vs Moyenne', color='white')
    plt.xlabel('Heures de travail / semaine', color='white')
    plt.ylabel('Moyenne', color='white')
    plt.gca().set_facecolor('#1e1e2e')
    plt.gcf().set_facecolor('#1e1e2e')
    plt.tick_params(colors='white')
    plt.tight_layout()
    plt.savefig('static/nuage_points.png')
    plt.close()

    # Graphique 3 : Régression
    X = df[['heures_travail']].values
    y = df['moyenne'].values
    reg = LinearRegression().fit(X, y)
    a = round(reg.coef_[0], 3)
    b = round(reg.intercept_, 3)
    plt.figure(figsize=(7, 4))
    plt.scatter(X, y, color='#f72585', label='Données', s=80)
    plt.plot(X, reg.predict(X), color='#00b4d8', linewidth=2, label=f'y = {a}x + {b}')
    plt.title('Droite de régression', color='white')
    plt.xlabel('Heures de travail', color='white')
    plt.ylabel('Moyenne', color='white')
    plt.legend(facecolor='#2d2d3f', labelcolor='white')
    plt.gca().set_facecolor('#1e1e2e')
    plt.gcf().set_facecolor('#1e1e2e')
    plt.tick_params(colors='white')
    plt.tight_layout()
    plt.savefig('static/regression.png')
    plt.close()

    # Graphique 4 : Camembert
    plt.figure(figsize=(7, 4))
    colors = ['#00b4d8', '#f72585', '#4cc9f0', '#7209b7', '#3a0ca3']
    df['filiere'].value_counts().plot.pie(
        autopct='%1.1f%%', startangle=90,
        colors=colors, textprops={'color': 'white'})
    plt.title('Répartition par filière', color='white')
    plt.ylabel('')
    plt.gcf().set_facecolor('#1e1e2e')
    plt.tight_layout()
    plt.savefig('static/camembert.png')
    plt.close()

    # Graphique 5 : Barres
    plt.figure(figsize=(7, 4))
    df['filiere'].value_counts().plot.bar(color='#00b4d8')
    plt.title("Nombre d'étudiants par filière", color='white')
    plt.xlabel('Filière', color='white')
    plt.ylabel('Nombre', color='white')
    plt.gca().set_facecolor('#1e1e2e')
    plt.gcf().set_facecolor('#1e1e2e')
    plt.tick_params(colors='white')
    plt.tight_layout()
    plt.savefig('static/barres.png')
    plt.close()

    return render_template('graphiques.html', vide=False)

# --- PAGE 5 : Menu graphiques ---
@app.route('/menu_graphiques')
def menu_graphiques():
    return render_template('menu_graphiques.html')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
