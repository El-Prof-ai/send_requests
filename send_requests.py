import pandas as pd
import requests
import json
from datetime import datetime
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Configuration
EXCEL_FILE_PATH = "file.xlsx"  # Remplacer par le chemin de votre fichier Excel
API_ENDPOINT = "http://192.168.88.229:8080/api/v1/traffic-violations"     # Remplacer par votre URL d'API
CHECK_INTERVAL = 10  # Intervalle de vérification en secondes

# Variable pour garder une trace du nombre de lignes traitées
last_processed_row = 0

def process_row_to_json(row):
    """Convertit une ligne du DataFrame en objet JSON"""
    try:
        capture_time = row.get('Capture time', datetime.now())
        if isinstance(capture_time, str):
            try:
                capture_time = pd.to_datetime(capture_time)
            except Exception:
                pass
        if isinstance(capture_time, datetime):
            timestamp = capture_time.isoformat()
        else:
            timestamp = str(capture_time)

        # Nettoyer la valeur de Confidence Level
        confidence_raw = row.get('Confidence Level', 0.0)
        if isinstance(confidence_raw, str):
            confidence_clean = confidence_raw.replace('%', '').strip()
            confidence = float(confidence_clean)
        else:
            confidence = float(confidence_raw)

        json_obj = {
            "plateNumber": str(row.get('Device Name', '')),
            "vehicleSpeed": float(row.get('Vehicle Speed', 0.0)),
            "localityName": str(row.get('localityName', 'Satellite City')),
            "imageProof": str(row.get('Vehicle Image', '')),
            "timestamp": timestamp,
            "cameraId": str(row.get('Channel(s)', 'CAM237')),
            "laneNumber": int(row.get('Lane No.', 0)),
            "direction": str(row.get('direction', 'NORD')),
            "vehicleType": str(row.get('Vehicle Type', '')),
            "confidence": confidence,
            "weatherConditions": str(row.get('weatherConditions', 'Pluie')),
            "speedLimit": float(row.get('speedLimit', 0.0))
        }
        return json_obj
    except Exception as e:
        print(f"Erreur lors de la conversion de la ligne en JSON: {e}")
        return None

def send_post_request(json_data):
    """Envoie une requête POST à l'endpoint API"""
    headers = {
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post(API_ENDPOINT, json=json_data, headers=headers)
        if response.status_code == 200 or response.status_code == 201:
            print(f"Requête réussie pour {json_data['plateNumber']}: {response.status_code}")
        else:
            print(f"Échec de la requête pour {json_data['plateNumber']}: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Erreur lors de l'envoi de la requête POST: {e}")

def process_excel_initial(file_path):
    """Traite toutes les lignes existantes du fichier Excel"""
    global last_processed_row
    try:
        df = pd.read_excel(file_path)
        for index, row in df.iterrows():
            json_obj = process_row_to_json(row)
            if json_obj:
                send_post_request(json_obj)
        last_processed_row = len(df)
        print(f"Traitement initial terminé. {last_processed_row} lignes traitées.")
    except Exception as e:
        print(f"Erreur lors du traitement initial du fichier Excel: {e}")

def check_new_rows(file_path):
    """Vérifie les nouvelles lignes dans le fichier Excel"""
    global last_processed_row
    try:
        df = pd.read_excel(file_path)
        total_rows = len(df)
        
        if total_rows > last_processed_row:
            print(f"Nouvelles lignes détectées: {total_rows - last_processed_row}")
            # Traiter uniquement les nouvelles lignes
            for index, row in df.iloc[last_processed_row:].iterrows():
                json_obj = process_row_to_json(row)
                if json_obj:
                    send_post_request(json_obj)
            last_processed_row = total_rows
    except Exception as e:
        print(f"Erreur lors de la vérification des nouvelles lignes: {e}")

class ExcelFileHandler(FileSystemEventHandler):
    """Gestionnaire d'événements pour surveiller les modifications du fichier Excel"""
    def __init__(self, file_path):
        self.file_path = file_path

    def on_modified(self, event):
        if not event.is_directory and event.src_path == self.file_path:
            print(f"Modification détectée dans {self.file_path}")
            check_new_rows(self.file_path)

def monitor_excel_file(file_path):
    """Surveille les modifications du fichier Excel"""
    event_handler = ExcelFileHandler(file_path)
    observer = Observer()
    observer.schedule(event_handler, path=file_path, recursive=False)
    observer.start()
    print(f"Surveillance du fichier {file_path} pour de nouvelles modifications...")
    
    try:
        while True:
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

def main():
    # Traiter les lignes existantes dans le fichier Excel
    process_excel_initial(EXCEL_FILE_PATH)
    
    # Lancer la surveillance pour les nouvelles lignes
    monitor_excel_file(EXCEL_FILE_PATH)

if __name__ == "__main__":
    main()