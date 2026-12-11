"""Paired matches using the official process-isolated game engine."""
import argparse
import csv
import json
import logging
import os
from pathlib import Path
from src.AgentProxy import AgentProxy, AgentLoadError, pausing_supported
from src.Colour import Colour
from src.Game import Game
from src.Player import Player

SPECS = {name: f'experiments.agents {name}' for name in ('UCTRandom','RAVERandom','UCTCurrent','RAVECurrent')}
SPECS.update(Naive='agents.DefaultAgents.NaiveAgent NaiveAgent', Group066='agents.Group066.Group066Agent Group066Agent')
FIELDS = ['pair','seed','player1','player2','winner','win_method','player1_move_time','player2_move_time','player1_turns','player2_turns','total_turns','total_game_time','warnings']

def play(a,b,seed,size,log):
    players=[]
    for i,(name,colour) in enumerate(zip((a,b),(Colour.RED,Colour.BLUE))):
        try:
            agent=AgentProxy(SPECS[name],colour,size,seed=seed+i)
        except AgentLoadError as exc:
            for p in players: p.agent.close()
            winner=(b,a)[i]
            Game.write_failed_load(str(log),loser=name,winner=winner,reason=str(exc))
            return dict(player1=a,player2=b,winner=winner,win_method='FAILED_LOAD')
        players.append(Player(name=name,agent=agent))
    return Game(player1=players[0],player2=players[1],board_size=size,logDest=str(log),verbose=False).run()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--a',choices=SPECS,default='RAVERandom'); p.add_argument('--b',choices=SPECS,default='UCTRandom')
    p.add_argument('--pairs',type=int,default=10); p.add_argument('--size',type=int,default=11)
    p.add_argument('--budget',type=float,default=280); p.add_argument('--seed',type=int,default=66000)
    p.add_argument('--c',type=float,default=.5); p.add_argument('--rave-bias',type=float,default=.02)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.a==args.b or args.pairs<1 or args.size<2 or not 0<args.budget<=280 or args.c<0 or args.rave_bias<0: p.error('Invalid experiment configuration')
    if not pausing_supported(): p.error('Use Linux, WSL or Docker for process isolation.')
    if 'Group066' in (args.a,args.b) and args.budget!=280: p.error('Group066 uses its original 280-second budget.')
    args.out.mkdir(parents=True,exist_ok=False)
    os.environ.update(HEX_EXPERIMENT_BUDGET=str(args.budget),HEX_EXPERIMENT_C=str(args.c),HEX_EXPERIMENT_RAVE=str(args.rave_bias))
    (args.out/'config.json').write_text(json.dumps(vars(args),default=str,indent=2))
    logging.getLogger().setLevel(logging.WARNING)
    with (args.out/'games.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS); writer.writeheader()
        for pair in range(args.pairs):
            seed=args.seed+2*pair
            for leg,(a,b) in enumerate(((args.a,args.b),(args.b,args.a))):
                log=args.out/f'pair_{pair:04}_{leg}.log'
                try:
                    result=play(a,b,seed,args.size,log)
                    if not result: raise RuntimeError('No engine result')
                except Exception as exc:
                    (args.out/f'pair_{pair:04}_{leg}.error').write_text(repr(exc))
                    result=dict(player1=a,player2=b,win_method='HARNESS_ERROR')
                warnings=sum(line.startswith('# WARNING') for line in log.read_text().splitlines()) if log.exists() else 0
                writer.writerow(dict(result,pair=pair,seed=seed,warnings=warnings)); f.flush()
                print(pair,leg,result.get('winner'),result['win_method'],flush=True)

if __name__=='__main__': main()
