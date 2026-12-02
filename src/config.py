import os

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "resume_screening"),
    "connection_timeout": 5,
}

DEMO_JOBS = [
{"id":1,"title":"Junior Data Scientist","company":"Demo Analytics","location":"Mohali","description":"Python Pandas NumPy SQL machine learning scikit-learn data analysis visualization statistics","skills":["python","pandas","numpy","sql","machine learning","scikit-learn","data analysis","statistics"]},
{"id":2,"title":"Machine Learning Engineer","company":"Demo AI Labs","location":"Chandigarh","description":"Python machine learning scikit-learn tensorflow keras numpy pandas deep learning SQL","skills":["python","machine learning","scikit-learn","tensorflow","keras","numpy","pandas","deep learning","sql"]},
{"id":3,"title":"Python Developer","company":"Demo Software","location":"Ludhiana","description":"Python SQL Flask Django REST API HTML CSS JavaScript Git problem solving","skills":["python","sql","flask","django","rest api","html","css","javascript","git"]},
{"id":4,"title":"Data Analyst","company":"Demo Business","location":"Remote","description":"Python Excel SQL pandas data analysis power bi statistics visualization","skills":["python","excel","sql","pandas","data analysis","power bi","statistics","visualization"]},
{"id":5,"title":"AI ML Intern","company":"Demo Innovations","location":"Mohali","description":"Python machine learning NLP natural language processing TensorFlow OpenCV pandas numpy","skills":["python","machine learning","nlp","natural language processing","tensorflow","opencv","pandas","numpy"]}
]
