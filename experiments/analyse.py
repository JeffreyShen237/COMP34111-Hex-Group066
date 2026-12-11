"""Summarise win rate, starting-side performance and weighted move time."""
import argparse
import csv
from collections import Counter
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('directory',type=Path); args=p.parse_args()
    with (args.directory/'games.csv').open() as f: rows=list(csv.DictReader(f))
    valid=[r for r in rows if r['winner'] in (r['player1'],r['player2'])]
    print('End states:',dict(Counter(r['win_method'] for r in rows)))
    print('Excluded harness errors:',len(rows)-len(valid))
    print('Games with rule warnings:',sum(int(r['warnings'])>0 for r in rows))
    summary=[]
    for name in sorted({r[k] for r in rows for k in ('player1','player2')}):
        games=[r for r in valid if name in (r['player1'],r['player2'])]
        wins=sum(r['winner']==name for r in games)
        timed=[(r,'player1' if r['player1']==name else 'player2') for r in games if r['win_method']!='FAILED_LOAD']
        seconds=sum(float(r[k+'_move_time']) for r,k in timed if r[k+'_move_time'])
        moves=sum(int(r[k+'_turns']) for r,k in timed if r[k+'_turns'])
        out=dict(agent=name,games=len(games),wins=wins,win_rate=wins/len(games) if games else '',mean_move_s=seconds/moves if moves else '',fault_losses=sum(r['winner']!=name and r['win_method']!='WIN' for r in games))
        for k,label in [('player1','starting_red'),('player2','starting_blue')]:
            side=[r for r in games if r[k]==name]; out[label+'_games']=len(side); out[label+'_wins']=sum(r['winner']==name for r in side)
        summary.append(out); print(out)
    if summary:
        with (args.directory/'summary.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)

if __name__=='__main__': main()
