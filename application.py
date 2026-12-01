from flask import Flask, request, render_template
from flask import Response
import pickle
import pandas as pd
import numpy as np

application = Flask(__name__)
app = application

# model = pickle.load(open("D:/Belajar Python/Project/Price House/Model/ModelFix.pkl", "rb"))

@app.route('/')
def index():
    return render_template("index.html")

@app.route('/predictData', methods = ['GET', 'POST'])
def predict_datapoint():
    result = ""

    if request.method == 'POST':

        # luas_tanah = float(request.form.get("Luas_Tanah"))
        # luas_bangunan = float(request.form.get("Luas_Bangunan"))
        # kamar_tidur = int(request.form.get("Kamar_Tidur"))
        # kamar_mandi = int(request.form.get("Kamar_Mandi"))
        # garasi = int(request.form.get("Garasi"))

        # # label_map = {
        # #     0: "ADA",
        # #     1: "TIDAK ADA"
        # # }

        # new_data = pd.DataFrame([{
        #     'luas_tanah' : luas_tanah,
        #     'luas_bangunan' : luas_bangunan,
        #     'kamar_tidur' : kamar_tidur,
        #     'kamar_mandi' : kamar_mandi,
        #     'encod_garasi' : garasi
        # }])

        # predict = model.predict(new_data)

        # predict_fix = np.expm1(predict[0])
        # result = f"Rp{(predict_fix*1_000_000):,.0f}".replace(',','.')

        return render_template('single_predict.html', result = result)

    else:
        return render_template('home.html')

if __name__=="__main__":
    app.run(host="0.0.0.0")