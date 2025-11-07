from flask import Flask, render_template, request
import requests
import json

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/buscar_pokemon', methods=['POST'])
def buscar_pokemon():
    nombre_pokemon = request.form['pokemon'].lower()
    
    try:
        # Hacer petición a la API de Pokémon
        url = f'https://pokeapi.co/api/v2/pokemon/{nombre_pokemon}'
        response = requests.get(url)
        
        if response.status_code == 200:
            datos_pokemon = response.json()
            
            # Extraer la información necesaria
            nombre = datos_pokemon['name'].capitalize()
            movimientos = [movimiento['move']['name'] for movimiento in datos_pokemon['moves'][:10]]
            tipos = [tipo['type']['name'] for tipo in datos_pokemon['types']]
            
            # Imágenes
            frente_default = datos_pokemon['sprites']['front_default']
            frente_shiny = datos_pokemon['sprites']['front_shiny']
            espalda_default = datos_pokemon['sprites']['back_default']
            espalda_shiny = datos_pokemon['sprites']['back_shiny']
            
            return render_template('pokemon.html', 
                                 nombre=nombre,
                                 movimientos=movimientos,
                                 tipos=tipos,
                                 frente_default=frente_default,
                                 frente_shiny=frente_shiny,
                                 espalda_default=espalda_default,
                                 espalda_shiny=espalda_shiny)
        else:
            error = f"Pokémon '{nombre_pokemon}' no encontrado"
            return render_template('index.html', error=error)
            
    except Exception as e:
        error = f"Error al buscar el Pokémon: {str(e)}"
        return render_template('index.html', error=error)

if __name__ == '__main__':
    app.run(debug=True)