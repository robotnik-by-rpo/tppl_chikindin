import csv

class W:

    def __init__(self, csv_name: str, header):
        self.f = open(csv_name, "w", newline="", encoding="utf-8")
        self.writer = csv.writer(self.f)
        self.writer.writerow(header)
        self.f.flush()
        
    def writerow(self, row):
        self.writer.writerow(row)
        self.f.flush()

    def close(self) -> None:
        self.f.close()