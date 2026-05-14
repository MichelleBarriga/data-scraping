from flask import Flask, render_template, request, redirect, url_for, flash, Response
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import os

app = Flask(__name__, static_folder='static')
app.secret_key = os.urandom(24)

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        start_date_str = request.form['start_date']
        end_date_str = request.form['end_date']
        newspaper = request.form['newspaper']

        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        except ValueError:
            flash("Formato de fecha incorrecto. Utilice el formato YYYY-MM-DD.", "error")
            return redirect(url_for('index'))

        if start_date > end_date:
            flash("La fecha de inicio no puede ser posterior a la fecha de fin.", "error")
            return redirect(url_for('index'))

        return redirect(url_for('scrape', start_date=start_date_str, end_date=end_date_str, newspaper=newspaper))

    return render_template('index.html')

@app.route('/scrape')
def scrape():
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    newspaper = request.args.get('newspaper')

    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    except ValueError:
        flash("Formato de fecha incorrecto. Utilice el formato YYYY-MM-DD.", "error")
        return redirect(url_for('index'))

    def generate():
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36'
        }

        newspaper_list = [newspaper] if newspaper != "todos" else ["opinion", "eldeber", "lostiempos", "eldiario", "elmundo"]
        total_days = (end_date - start_date).days + 1
        total_iterations = total_days * len(newspaper_list)
        current_iteration = 0

        filename = "Noticias.txt" if newspaper == "todos" else f"{newspaper.capitalize()}.txt"

        with open(filename, "w", encoding="utf-8") as f:
            for fecha_actual in (start_date + timedelta(days=n) for n in range(total_days)):
                for paper in newspaper_list:
                    if paper == "opinion":
                        scrape_opinion(fecha_actual, f, headers)
                    elif paper == "eldeber":
                        scrape_eldeber(fecha_actual, f, headers)
                    elif paper == "lostiempos":
                        scrape_lostiempos(fecha_actual, f, headers)
                    elif paper == "eldiario":
                        scrape_eldiario(fecha_actual, f, headers)
                    elif paper == "elmundo":
                        scrape_elmundo(fecha_actual, f, headers)

                    current_iteration += 1
                    yield f"data:{(current_iteration / total_iterations) * 100}\n\n"

    return Response(generate(), mimetype='text/event-stream')

def obtener_fecha_enlace(fecha, formato):
    return fecha.strftime(formato)

def scrape_opinion(fecha_actual, f, headers):
    base_url_opinion = "https://www.opinion.com.bo/archive/content/"
    f.write(f"\nFecha: {fecha_actual.strftime('%d-%m-%Y')} (Opinion)\n\n")
    page_number = 1
    while True:
        url_opinion = f"{base_url_opinion}{obtener_fecha_enlace(fecha_actual, '%Y/%m/%d')}/?page={page_number}"
        try:
            response = requests.get(url_opinion, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            titles = soup.find_all('h2', class_='title title-article')
            if not titles:
                break
            for title in titles:
                f.write(title.text.strip() + "\n")
            page_number += 1
        except requests.exceptions.RequestException as e:
            print(f"Error al acceder a la página {url_opinion}: {e}")
            break

def scrape_eldeber(fecha_actual, f, headers):
    base_url_eldeber = "https://eldeber.com.bo/ultimas-noticias/"
    url_eldeber = f"{base_url_eldeber}{obtener_fecha_enlace(fecha_actual, '%d-%m-%Y')}"
    f.write(f"\nFecha: {fecha_actual.strftime('%d-%m-%Y')} (El Deber)\n\n")
    try:
        response = requests.get(url_eldeber, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        enlaces = soup.find_all('a', class_='jsx-742874305 nota-link')
        enlaces_texto = [enlace.get_text() for enlace in enlaces]
        enlaces_texto = enlaces_texto[:-6]
        for texto in enlaces_texto:
            f.write(texto + '\n')
    except requests.exceptions.RequestException as e:
        print(f"Error al acceder a la página {url_eldeber}: {e}")

def scrape_lostiempos(fecha_actual, f, headers):
    base_url_lostiempos = "https://www.lostiempos.com/hemeroteca-fecha?fecha="
    f.write(f"\nFecha: {fecha_actual.strftime('%d-%m-%Y')} (Los Tiempos)\n\n")
    page_number = 0
    while True:
        url_lostiempos = f"{base_url_lostiempos}{obtener_fecha_enlace(fecha_actual, '%m/%d/%Y')}&seccion=All&page={page_number}"
        try:
            response = requests.get(url_lostiempos)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            titles = soup.find_all('div', class_='views-field-title term-[tid]')
            if not titles:
                break
            for title in titles:
                f.write(title.text.strip() + "\n")
            page_number += 1
        except requests.exceptions.RequestException as e:
            print(f"Error al acceder a la página {url_lostiempos}: {e}")
            break

def scrape_eldiario(fecha_actual, f, headers):
    base_url_eldiario = "https://www.eldiario.net/portal/"
    pagina = 1
    f.write(f"\nFecha: {fecha_actual.strftime('%d-%m-%Y')} (El Diario)\n\n")
    
    while True:
        url_eldiario = f"{base_url_eldiario}{obtener_fecha_enlace(fecha_actual, '%Y/%m/%d')}/page/{pagina}/"
        try:
            response = requests.get(url_eldiario, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            enlaces = soup.find_all('h3', class_='entry-title td-module-title')
            #enlaces_texto = [encabezado.get_text().strip() for encabezado in encabezados
            #                 if 'text-primary' not in encabezado.get('class', []) and 'EL LUSTRA' not in encabezado.get_text().strip()]
            enlaces_texto = [enlace.get_text() for enlace in enlaces]
            enlaces_texto = enlaces_texto[:-10]
            if not enlaces_texto:
                break
            for texto in enlaces_texto:
                f.write(texto + '\n')
            pagina += 1
        except requests.RequestException as e:
            print(f"Error al acceder a {url_eldiario}: {e}")
            break


def scrape_elmundo(fecha_actual, f, headers):
    base_url_elmundo = "https://www.elmundo.es/elmundo/hemeroteca/"
    f.write(f"\nFecha: {fecha_actual.strftime('%d-%m-%Y')} (El Mundo)\n\n")
    page_number = ""
    while True:
        url_elmundo = f"{base_url_elmundo}{obtener_fecha_enlace(fecha_actual, '%Y/%m/%d/')}noticias{page_number}.html"
        try:
            response = requests.get(url_elmundo, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            titles = soup.find_all('h2', class_='ue-c-cover-content__headline')
            if not titles:
                break
            for title in titles:
                f.write(title.text.strip() + "\n")
            if page_number == "":
                page_number = 2
            else:
                page_number += 1
        except requests.exceptions.RequestException as e:
            print(f"Error al acceder a la página {url_elmundo}: {e}")
            break

if __name__ == '__main__':
    app.run(debug=True)
