from celery import Celery
from time import sleep

app = Celery('tasks', broker='redis://localhost:6379/0', backend='redis://localhost:6379/0')


@app.task
def process_data(data):
    # Simulate data processing
    i=0
    while i < 5:
        sleep(1)  # Simulating a time-consuming task
        i += 1
        print(f"Processing... {i}/5")
    
    return data.upper()  # Example processing: converting data to uppercase