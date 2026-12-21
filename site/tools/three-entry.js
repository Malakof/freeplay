// Entry for site/vendor/three.min.js: only what site/js/play.js uses. Rebuild (three r187 from npm):
//   npx esbuild site/tools/three-entry.js --bundle --minify --format=esm --outfile=site/vendor/three.min.js
export { AdditiveBlending, BackSide, Box3, BoxGeometry, BufferAttribute, CanvasTexture, ClampToEdgeWrapping, Color, DirectionalLight, DoubleSide, Group, InstancedMesh, LatheGeometry, LinearFilter, MathUtils, Mesh, MeshBasicMaterial, MeshStandardMaterial, NeutralToneMapping, Object3D, PMREMGenerator, PerspectiveCamera, PlaneGeometry, Raycaster, RepeatWrapping, SRGBColorSpace, Scene, ShadowMaterial, Texture, Vector2, Vector3, VideoTexture, VSMShadowMap, WebGLRenderer } from 'three';
export { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
export { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
export { toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
