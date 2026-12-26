from pathlib import Path
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
rng=np.random.default_rng(42)
# Synthetic intervals and JSON body sizes: not captured attack data.
normal=np.column_stack((rng.uniform(4,7,1000),rng.uniform(65,180,1000)))
fast=np.column_stack((rng.uniform(.1,2.5,500),rng.uniform(65,180,500)))
large=np.column_stack((rng.uniform(4,7,500),rng.uniform(220,500,500)))
X=np.vstack((normal,fast,large)); y=np.array([0]*1000+[1]*1000)
np.savetxt('training_demo.csv',np.column_stack((X,y)),delimiter=',',header='interval_seconds,body_bytes,label',comments='')
a,b,c,d=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
m=RandomForestClassifier(n_estimators=100,random_state=42).fit(a,c)
print('SYNTHETIC evaluation only:'); print(classification_report(d,m.predict(b)))
joblib.dump(m,'model.joblib'); print('model.joblib saved')
