# run.py
from app import create_app

app = create_app()

@app.route('/')
def home():
    return "Property AI Makassar - Setup Berhasil!"

if __name__ == '__main__':
    app.run(debug=True, port=5000)