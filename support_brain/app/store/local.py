'''
This file contains LocalStore which inherits from ContextStore
and implements all the three methods
'''
from app.store.base import ContextStore, Fix, Hit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class LocalStore(ContextStore):
    def __init__(self):
        self.fix_list: list[Fix] = []
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.traces: list[dict] = []

    def write_fix(self, fix):
        self.fix_list.append(fix)
        return fix.ticket_id

    def log_trace(self, ticket_id, step, data):
        self.traces.append({"ticket_id": ticket_id, "step": step, "data": data})

    def search(self, query, limit=3)-> list[Hit]:
        if not self.fix_list:
            return []

        docs = [f"{f.category}: {f.issue_description}" for f in self.fix_list]
        X = self.vectorizer.fit_transform(docs)
        y = self.vectorizer.transform([query])
        score = cosine_similarity(y, X)[0]

        #best matches first
        ranked = sorted(zip(self.fix_list, score), key=lambda p: p[1], reverse=True)

        return [Hit(fix=f, score=float(s)) for f, s in ranked[:limit]]
    

        
        