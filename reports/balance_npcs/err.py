import sys; sys.path.insert(0,'reports/balance_npcs'); sys.path.insert(0,'.')
import variants as V
V.patch('only_apprentice')
from sim.run import play_game
n=0
for i in range(150):
    r=play_game('bastion',0,'combo',41000+i,False,'neural','models/mnemos_cp4.zip','ghost',True)
    if 'error' in r: print(r['trace'][-600:]); break
