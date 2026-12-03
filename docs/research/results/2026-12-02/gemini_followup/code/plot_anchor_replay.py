"""Static scientific plot; includes adversely affected modalities."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument('summary',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
data=json.loads(args.summary.read_text(encoding='utf-8'))
groups=list(data['per_modality'])
x=np.arange(len(groups))
fig,ax=plt.subplots(figsize=(11,5))
before=[100*data['per_modality'][g]['before'] for g in groups]
after=[100*data['per_modality'][g]['after'] for g in groups]
ax.bar(x-.19,before,.38,label='Before',color='#697686')
ax.bar(x+.19,after,.38,label='Text-anchor policy',color='#168575')
ax.set_xticks(x,groups)
ax.set_ylim(0,110)
ax.set_ylabel('Recall@5 (%)')
ax.set_title('Replay of cached development rankings: 60 questions per modality')
ax.legend(loc='upper left',bbox_to_anchor=(0,1.16),ncols=2,frameon=False)
for i,(a,b) in enumerate(zip(before,after)):
    if b<a:
        ax.annotate(f'{b-a:.2f} pp',(i+.19,b),xytext=(0,6),textcoords='offset points',ha='center',color='#b13232')
fig.text(.5,.015,'420 development questions; 68 improve, 5 worsen. Not fresh retrieval or measured QA quality.',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.045,1,1])
fig.savefig(args.output,dpi=170)
plt.close(fig)
