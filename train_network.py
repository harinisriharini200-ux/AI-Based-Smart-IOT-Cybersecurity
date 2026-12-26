from pathlib import Path
import numpy as np, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from network.features import FEATURES
rng=np.random.default_rng(42)
rows=[]
for label in [0,1]:
    for i in range(1000):
        packets=int(rng.integers(5,90) if label==0 else rng.integers(90,800))
        syn=int(rng.integers(0,min(packets,10)+1) if label==0 else rng.integers(10,min(packets,150)+1))
        rst=int(rng.integers(0,min(packets,3)+1) if label==0 else rng.integers(0,min(packets,60)+1))
        rows.append([packets,syn,rst,5,6,1,label])
arr=np.array(rows); X=arr[:,:-1]; y=arr[:,-1]
np.savetxt('network_training_demo.csv',arr,delimiter=',',header=','.join(FEATURES+['label']),comments='')
a,b,c,d=train_test_split(X,y,test_size=.2,stratify=y,random_state=42)
m=RandomForestClassifier(n_estimators=100,random_state=42).fit(a,c)
print('Synthetic network evaluation only:'); print(classification_report(d,m.predict(b)))
joblib.dump(m,'network_model.joblib')
