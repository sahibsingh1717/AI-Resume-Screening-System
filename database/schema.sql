CREATE DATABASE IF NOT EXISTS resume_screening;
USE resume_screening;

CREATE TABLE IF NOT EXISTS candidates (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(150), email VARCHAR(150), resume_filename VARCHAR(255),
 extracted_text LONGTEXT, skills TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS jobs (
 id INT AUTO_INCREMENT PRIMARY KEY,
 title VARCHAR(150) NOT NULL, company VARCHAR(150), location VARCHAR(150),
 description LONGTEXT, skills TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS screening_results (
 id INT AUTO_INCREMENT PRIMARY KEY, candidate_id INT, job_id INT,
 similarity_score DECIMAL(6,2), skill_score DECIMAL(6,2), combined_score DECIMAL(6,2),
 matched_skills TEXT, missing_skills TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(candidate_id) REFERENCES candidates(id),
 FOREIGN KEY(job_id) REFERENCES jobs(id)
);

INSERT INTO jobs(title,company,location,description,skills) VALUES
('Junior Data Scientist','Demo Analytics','Mohali','Python Pandas NumPy SQL machine learning scikit-learn data analysis visualization statistics','python,pandas,numpy,sql,machine learning,scikit-learn,data analysis,statistics'),
('Machine Learning Engineer','Demo AI Labs','Chandigarh','Python machine learning scikit-learn tensorflow keras numpy pandas deep learning SQL','python,machine learning,scikit-learn,tensorflow,keras,numpy,pandas,deep learning,sql'),
('Python Developer','Demo Software','Ludhiana','Python SQL Flask Django REST API HTML CSS JavaScript Git problem solving','python,sql,flask,django,rest api,html,css,javascript,git'),
('Data Analyst','Demo Business','Remote','Python Excel SQL pandas data analysis power bi statistics visualization','python,excel,sql,pandas,data analysis,power bi,statistics,visualization'),
('AI ML Intern','Demo Innovations','Mohali','Python machine learning NLP natural language processing TensorFlow OpenCV pandas numpy','python,machine learning,nlp,natural language processing,tensorflow,opencv,pandas,numpy');
