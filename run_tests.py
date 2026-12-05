import csv
import time
import requests
import jiwer
import os
from pathlib import Path

API_URL = "http://127.0.0.1:8000/api/ask"
CORPUS_DIR = Path("corpus")
CSV_INPUT = CORPUS_DIR / "datos.csv"
CSV_OUTPUT = "resultados.csv"

def normalizar(texto):
    import unicodedata
    texto = texto.lower()
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    return texto.strip()

def run_tests():
    resultados = []
    if not os.path.exists(CSV_INPUT):
        print(f"Error: No se encuentra {CSV_INPUT}")
        return

    with open(CSV_INPUT, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            archivo = row['archivo']
            frase_esperada = row['frase']
            comando_esperado = row['comando_esperado']
            ruta_audio = CORPUS_DIR / archivo
            
            if not ruta_audio.exists():
                continue
                
            print(f"Probando {archivo}...")
            start_time = time.perf_counter()
            try:
                with open(ruta_audio, 'rb') as audio_file:
                    files = {'audio': (archivo, audio_file, 'audio/m4a')}
                    response = requests.post(API_URL, files=files)
                
                end_time = time.perf_counter()
                latencia_ms = round((end_time - start_time) * 1000)
                
                if response.status_code == 200:
                    data = response.json()
                    pregunta_obtenida = data.get('question', '')
                    comando_obtenido = data.get('command', '')
                    
                    wer = jiwer.wer(normalizar(frase_esperada), normalizar(pregunta_obtenida))
                    acierto = "OK" if comando_obtenido == comando_esperado else "FALLA"
                    
                    resultados.append({
                        'archivo': archivo, 'frase_esperada': frase_esperada,
                        'transcripcion': pregunta_obtenida, 'wer': round(wer, 2),
                        'comando_esperado': comando_esperado, 'comando_obtenido': comando_obtenido,
                        'acierto': acierto, 'latencia_ms': latencia_ms, 'estado_http': response.status_code
                    })
            except Exception as e:
                print(f"Error en {archivo}: {e}")

    if resultados:
        with open(CSV_OUTPUT, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=resultados[0].keys())
            writer.writeheader()
            writer.writerows(resultados)
        print(f"\nResultados guardados en {CSV_OUTPUT}")

if __name__ == "__main__":
    run_tests()