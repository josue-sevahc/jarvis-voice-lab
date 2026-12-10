"""Actual upstream Piper/VITS training smoke on authorized synthetic audio.

Uses a reduced-width architecture from scratch, not a fine-tuned production voice.
No external MOS/download hooks. Run isolated after other neural workers unload.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from voice_lab.paths import ROOT,read_json,atomic_json
from voice_lab.references import import_reference,prepare_dataset
from voice_lab.hardware import guard

def prepare():
    rows=[read_json(p) for p in (ROOT/'outputs').glob('*.json')]
    selected={}
    for row in rows:
        if row.get('model_id')=='sherpa-kokoro' and row.get('voice')=='pm_alex' and 1<row.get('duration_seconds',0)<15:
            selected.setdefault(row['text'],row)
    if len(selected)<4:raise ValueError('Need at least four completed Kokoro Alex phrases')
    items=[]
    for row in list(selected.values())[:10]:
        ref=import_reference(ROOT/row['path'],'Laboratory-generated Kokoro-82M Alex; Apache-2.0 weights; synthetic training smoke only',True,row['text'])
        items.append({'path':ref['path'],'text':row['text']})
    return prepare_dataset(items,'synthetic-kokoro')

def train():
    guard(ram_mb=3200,disk_mb=650)
    import torch
    torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(42)
    import piper_tts
    piper_tts.__path__.append(str(ROOT/'external/piper1-gpl/src/piper_tts'))
    import lightning as L
    from piper_tts.train.vits.dataset import VitsDataModule
    from piper_tts.train.vits.lightning import VitsModel
    d=ROOT/'datasets/synthetic-kokoro';out=ROOT/'outputs/piper-training';out.mkdir(exist_ok=True)
    data=VitsDataModule(csv_path=d/'metadata.csv',audio_dir=d/'audio',cache_dir=d/'cache',espeak_voice='pt-br',
                       config_path=out/'pt_BR-lab-smoke.onnx.json',voice_name='lab-smoke',batch_size=1,
                       validation_split=.2,num_test_examples=1,num_workers=0,trim_silence=False)
    config=dict(batch_size=1,inter_channels=32,hidden_channels=32,filter_channels=128,n_layers=2,n_layers_q=2,
                upsample_initial_channel=32,segment_size=8192,mos_metric='none',learning_rate=1e-4)
    model=VitsModel(**config)
    trainer=L.Trainer(accelerator='cpu',devices=1,max_steps=4,max_epochs=2,logger=False,enable_checkpointing=False,
                      enable_progress_bar=False,num_sanity_val_steps=0,limit_val_batches=1,default_root_dir=out)
    t=time.perf_counter();trainer.fit(model,datamodule=data);elapsed=time.perf_counter()-t
    checkpoint=out/'smoke.ckpt';trainer.save_checkpoint(checkpoint,weights_only=True)
    report={'status':'TRAINING_SMOKE_PASS','seconds':elapsed,'global_step':trainer.global_step,
            'manual_optimization_steps_per_batch':2,'config':config,'checkpoint':str(checkpoint.relative_to(ROOT)),
            'metrics':{k:float(v) for k,v in trainer.callback_metrics.items()},
            'purpose':'Reduced-width Piper/VITS from scratch; not a fine-tune or quality voice',
            'production_quality':False,'exported':False}
    atomic_json(ROOT/'reports/piper-training.json',report);print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','train']);a=p.parse_args()
    if a.action=='prepare':print(json.dumps(prepare(),ensure_ascii=False)[:800])
    else:train()
