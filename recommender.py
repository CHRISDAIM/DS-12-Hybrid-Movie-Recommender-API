"""Item-neighbour recommendation with collaborative and genre signals."""
import numpy as np, pandas as pd, zipfile
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize
from collections import defaultdict
from common import source,save

URL="https://files.grouplens.org/datasets/movielens/ml-100k.zip"
def ingest():
    with source("movies.zip",URL) as (path,p):
        with zipfile.ZipFile(path) as z:
            d=pd.read_csv(z.open("ml-100k/u.data"),sep="\t",header=None,names=["user","movie","rating","ts"])
            catalog=pd.read_csv(z.open("ml-100k/u.item"),sep="|",header=None,encoding="latin-1")
    if d.duplicated(["user","movie"]).any() or not d.rating.between(1,5).all(): raise ValueError("invalid MovieLens schema")
    return d.sort_values("ts"),catalog.set_index(0).sort_index(),p
def norm_max(v):
    return v/v.max() if v.max()>0 else v
class Engine:
    def __init__(self,train,cat):
        self.ids=cat.index.to_numpy()
        self.title=cat[1].to_dict()
        self.ix={i:j for j,i in enumerate(self.ids)}
        hits=train[train.rating>=4]
        counts=hits.groupby("movie").size().reindex(self.ids,fill_value=0).to_numpy()
        self.pop=norm_max(np.log1p(counts))
        im=csr_matrix((np.ones(len(hits),dtype=np.float32),(hits.movie.map(self.ix),hits.user)),shape=(len(cat),train.user.max()+1))
        im=normalize(im)
        self.cf=(im@im.T).toarray()
        content=normalize(cat.iloc[:,4:].to_numpy(dtype=np.float32))
        self.content=content@content.T
        self.profile={u:i.movie.tail(15).tolist() for u,i in hits.groupby("user")}
        self.seen={u:set(i.movie) for u,i in train.groupby("user")}
    def rank(self, liked, excluded=(), mode="hybrid", alpha=.65, k=10):
        keep=[self.ix[i] for i in liked if i in self.ix]
        score=self.pop.copy()
        if keep and mode!="popular":
            cf=norm_max(self.cf[keep].mean(axis=0))
            ct=norm_max(self.content[keep].mean(axis=0))
            if mode=="collaborative": score=cf+.04*self.pop
            elif mode=="content": score=ct+.04*self.pop
            elif mode=="hybrid": score=.9*(alpha*cf+(1-alpha)*ct)+.1*self.pop
            else: raise ValueError("unknown mode")
        blocked=list(set(keep)|{self.ix[i] for i in excluded if i in self.ix})
        score[blocked]=-np.inf
        ranked=np.argsort(-score,kind="stable")[:k]
        return self.ids[ranked[np.isfinite(score[ranked])]].tolist()
def evaluate(engine,holdout,mode,alpha=.65,k=10):
    out=defaultdict(list)
    for u,rows in holdout[holdout.rating>=4].groupby("user"):
        g=set(rows.movie)-engine.seen.get(u,set())
        if not g: continue
        history=engine.profile.get(u,[])
        ranked=engine.rank(history,engine.seen.get(u,()),mode,alpha,k)
        ishit=np.asarray([i in g for i in ranked])
        dcg=float(np.sum(ishit/np.log2(np.arange(len(ranked))+2)))
        ideal=float(np.sum(1/np.log2(np.arange(min(k,len(g)))+2)))
        for segment in (["all","known_positive_history"] if history else ["all","cold_no_positive_history"]):
            out[segment].append((ishit.sum()/len(g),dcg/ideal))
    return {k:{"users":len(v),"recall_at_10":np.mean(v,axis=0)[0],"ndcg_at_10":np.mean(v,axis=0)[1]} for k,v in out.items()}
def main():
    d,cat,p=ingest()
    lo,hi=d.ts.quantile([.7,.85])
    train,val,test=d[d.ts<lo],d[(d.ts>=lo)&(d.ts<hi)],d[d.ts>=hi]
    engine=Engine(train,cat)
    cands={a:evaluate(engine,val,"hybrid",a)["all"]["ndcg_at_10"] for a in [.25,.5,.65,.8]}
    best=max(cands,key=cands.get)
    engine=Engine(d[d.ts<hi],cat)
    methods={m:evaluate(engine,test,m,best) for m in ["popular","collaborative","content","hybrid"]}
    save({"source":p,"training_ratings":int((d.ts<hi).sum()),"holdout_ratings":len(test),"holdout_start_utc":pd.to_datetime(hi,unit="s",utc=True).isoformat(),"validation_ndcg_by_alpha":cands,"selected_alpha":best,"methods":methods,"monitoring":["recommended coverage at K, popularity concentration and cold-start rate","validate time-based ranking when new ratings mature","measure exposure and actual usage only via randomized online test"]})
if __name__=="__main__": main()
