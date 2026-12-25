// The astronaut who works at Luna Yard: the ship's own EVA suit in a light web model (src/wayfarer/export/yard_worker.py, built with the site).
// loadYardWorker() gives the createFigure of yard-scene.js, or null where the model cannot be had, so the yard keeps its simple workers.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const NODES = { fitter: 'Worker_Fitter', crew: 'Worker_Crew' };
let loading = null;

export function loadYardWorker({ url = '../yard_worker.glb', decoder = '../../viewer/vendor/three/draco/' } = {}) {
  loading ??= load(url, decoder).catch(error => {
    loading = null;
    console.warn('yard worker not loaded', error);
    return null;
  });
  return loading;
}

async function load(url, decoder) {
  const draco = new DRACOLoader().setDecoderPath(decoder);
  try {
    const { scene } = await new GLTFLoader().setDRACOLoader(draco).loadAsync(url);
    const figures = Object.fromEntries(Object.entries(NODES).map(([role, name]) => [role, scene.getObjectByName(name)]));
    if (!figures.fitter || !figures.crew) throw new Error('the model lacks a figure');
    return ({ role }) => figures[role].clone();
  } finally { draco.dispose(); }
}
