import numpy as np
import pandas as pd
from recommender import Engine

def test_cold_start_and_exclusions():
    d=pd.DataFrame([(1,1,5),(2,1,4),(2,2,5)],columns=['user','movie','rating'])
    c=pd.DataFrame({1:['a','b','c'],2:[None]*3,3:[None]*3,4:[None]*3,5:[1,1,0],6:[0,0,1]},index=[1,2,3])
    e=Engine(d,c)
    assert e.rank([],k=1)==[1]
    assert 1 not in e.rank([1],k=3)
