from flask import Flask

app = Flask(__name__)

@app.get("/")
def index():
  return "<h1>Photos</h1>
if __name__ == "__main__":
  app.run(debug=True, port=5001)
