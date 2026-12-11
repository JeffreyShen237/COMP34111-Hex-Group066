import csv, random, time, argparse
from agents.Group066.search import Search
from agents.Group066.rollout import Rollout
from agents.Group066.hex_board import HexBoard, RED, BLUE, opponent
BASE=dict(c=.5,rave_bias=.02,min_visits=1000,share=.7,ratio=3,interval=500)
GRID=dict(c=[.3,.8],rave_bias=[.01,.05],min_visits=[600,1500],share=[.6,.8],ratio=[2.5,4],interval=[250], control=[0], combined=[0])
class Tuned(Search):
    def __init__(self, cfg):
        super().__init__(Rollout(), **cfg)
class Clock:
    def __init__(self,n): self.n=n; self.i=0
    def should_stop(self):
        self.i+=1; return self.i>self.n

def game(cfg,side,seed,size,iters):
    board=HexBoard(size); bots=[Tuned(cfg),Tuned(BASE)]; states=[random.Random(seed).getstate(),random.Random(seed+1).getstate()]; times=[0.,0.]; moves=[0,0]; colours=[side,opponent(side)]; turn=RED
    while board.winner() is None:
        i=colours.index(turn); random.setstate(states[i]); t=time.perf_counter(); cell=bots[i].choose_move(board,turn,Clock(iters)); times[i]+=time.perf_counter()-t; states[i]=random.getstate(); moves[i]+=1
        assert cell in board.empties
        board.play(cell,turn); turn=opponent(turn)
    return int(board.winner()==side),*times,*moves

def main():
    p=argparse.ArgumentParser(); p.add_argument('--size',type=int,default=5); p.add_argument('--iterations',type=int,default=1500); p.add_argument('--pairs',type=int,default=2); p.add_argument('--out',default='sweep.csv'); a=p.parse_args()
    with open(a.out,'w',newline='') as f:
        w=csv.writer(f); w.writerow(['parameter','value','seed','side','win','candidate_seconds','baseline_seconds','candidate_moves','baseline_moves'])
        for k,vals in GRID.items():
            for v in vals:
                for j in range(a.pairs):
                    for side in (RED,BLUE):
                        cfg = dict(BASE) if k == "control" else dict(BASE,c=.3,rave_bias=.01,ratio=2.5) if k == "combined" else dict(BASE,**{k:v}); r=game(cfg,side,66000+j*2,a.size,a.iterations); w.writerow([k,v,66000+j*2,side,*r]); f.flush()
if __name__=='__main__': main()
