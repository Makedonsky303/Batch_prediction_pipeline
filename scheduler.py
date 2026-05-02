import schedule, time, os

def job():
    os.system("python pipeline.py")

schedule.every(5).minutes.do(job)

while True:
    schedule.run_pending()
    time.sleep(1)