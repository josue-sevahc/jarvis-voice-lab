"""Actual upstream Piper/VITS training smoke on authorized synthetic audio.

Uses medium or explicitly compact architecture from scratch; never a production voice.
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

def train(compact=False,resume=False,dataset='synthetic-kokoro',steps=4):
    guard(ram_mb=1500 if compact else 3200,disk_mb=650)
    import fcntl
    lease=(ROOT/'.cache/runtime.lock').open('a')
    try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Unload the active laboratory worker before training')
    import torch
    torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(42)
    import piper_tts
    piper_tts.__path__.insert(0,str(ROOT/'external/piper1-gpl/src/piper_tts'))
    import lightning as L
    from piper_tts.train.vits.dataset import VitsDataModule
    from piper_tts.train.vits.lightning import VitsModel
    from voice_lab.training import locations
    d,out,model_id=locations(dataset);out.mkdir(exist_ok=True)
    if not 4<=steps<=8:raise ValueError('Manual steps4–8 only')
    config_path=out/f'config-{time.time_ns()}.json'
    data=VitsDataModule(csv_path=d/'metadata.csv',audio_dir=d/'audio',cache_dir=d/'cache',espeak_voice='pt-br',
                       config_path=config_path,voice_name='lab-smoke',batch_size=1,
                       validation_split=.2,num_test_examples=1,num_workers=0,trim_silence=False)
    config=dict(batch_size=1,segment_size=8192,mos_metric='none',learning_rate=1e-4)
    if compact:config.update(inter_channels=96,hidden_channels=96,filter_channels=384,n_layers=4,upsample_initial_channel=128)
    model=VitsModel(**config)
    if compact:
        # Exercise real adversarial G/D updates within the current shared RAM.
        # Preserve every checkpoint key for the unmodified upstream exporter.
        for disc in list(model.model_d.discriminators)[1:]:disc.requires_grad_(False)
        def scale_only(y,y_hat):
            real,real_features=model.model_d.discriminators[0](y)
            fake,fake_features=model.model_d.discriminators[0](y_hat)
            return [real],[fake],[real_features],[fake_features]
        model.model_d.forward=scale_only
    trainer=L.Trainer(accelerator='cpu',devices=1,max_steps=steps,max_epochs=4,logger=False,enable_checkpointing=False,
                      enable_progress_bar=False,num_sanity_val_steps=0,limit_val_batches=1,default_root_dir=out)
    resumed_from=None
    if resume:
        resumed_from=ROOT/read_json(out/'training.json',{}).get('checkpoint',str((out/'smoke.ckpt').relative_to(ROOT)))
        if not resumed_from.exists():raise ValueError('No smoke checkpoint to warm-start')
        state=torch.load(resumed_from,map_location='cpu',weights_only=True)
        model.load_state_dict(state['state_dict'],strict=True)
    t=time.perf_counter();trainer.fit(model,datamodule=data);elapsed=time.perf_counter()-t
    checkpoint=out/('smoke-'+str(time.time_ns())+'.ckpt' if resume else 'smoke.ckpt')
    if checkpoint.exists():checkpoint=out/('smoke-'+str(time.time_ns())+'.ckpt')
    trainer.save_checkpoint(checkpoint,weights_only=True)
    report={'status':'TRAINING_SMOKE_PASS','seconds':elapsed,'global_step':trainer.global_step,
            'manual_optimization_steps_per_batch':2,'dataset':dataset,'config_path':str(config_path.relative_to(ROOT)),'source_manifest':str((d/'manifest.json').relative_to(ROOT)),'config':config,'checkpoint':str(checkpoint.relative_to(ROOT)),
            'metrics':{k:float(v) for k,v in trainer.callback_metrics.items()},
            'architecture':'compact resource-bounded VITS' if compact else 'default medium VITS',
            'discriminator_training':'scale discriminator active; five period discriminators frozen/skipped, checkpoint keys preserved' if compact else 'full multi-period discriminator',
            'purpose':f'Piper/VITS experimental {trainer.global_step} manual G/D steps; not a quality voice',
            'production_quality':False,'exported':False,'resumed_from':str(resumed_from.relative_to(ROOT)) if resumed_from else None,'resume_scope':'weights-only warm-start; optimizer and step counter restart, not exact training continuation'}
    previous=read_json(out/'training.json',read_json(ROOT/'reports/piper-training.json',{}) if dataset=='synthetic-kokoro' else {})
    if previous:atomic_json(out/'history'/f'training-{time.time_ns()}.json',previous)
    atomic_json(out/'training.json',report)
    if dataset=='synthetic-kokoro':atomic_json(ROOT/'reports/piper-training.json',report)
    print(json.dumps(report,indent=2))
    fcntl.flock(lease,fcntl.LOCK_UN);lease.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','train']);p.add_argument('--compact',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--dataset',default='synthetic-kokoro');p.add_argument('--steps',type=int,default=4);a=p.parse_args()
    if a.action=='prepare':print(json.dumps(prepare(),ensure_ascii=False)[:800])
    else:train(a.compact,a.resume,a.dataset,a.steps)
