import React, { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { Environment, useAnimations, useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { avatarConfig } from '../config/avatar'

function pickClipName(candidates, names) {
  for (const name of candidates) {
    if (!name) continue
    const match = names.find((n) => n.toLowerCase() === String(name).toLowerCase())
    if (match) return match
  }
  return names[0] || null
}

function Avatar({ modelUrl, speaking = false, listening = false, clipOverrides = {}, onAnimationList, onLoaded }) {
  const model = useGLTF(modelUrl)
  const group = useRef()
  const { actions, names } = useAnimations(model.animations || [], group)
  const [transform, setTransform] = useState({ scale: 1, y: 0 })

  const idleClip = useMemo(
    () => pickClipName([clipOverrides.idle, avatarConfig.idleAnimation, 'idle', 'stand', 'default'], names),
    [names, clipOverrides.idle],
  )
  const talkClip = useMemo(
    () => pickClipName([clipOverrides.talk, avatarConfig.talkAnimation, 'talk', 'speaking', 'speak', 'speech'], names),
    [names, clipOverrides.talk],
  )
  const listenClip = useMemo(
    () => pickClipName([clipOverrides.listen, avatarConfig.listenAnimation, 'listening', 'listen'], names),
    [names, clipOverrides.listen],
  )

  useEffect(() => {
    onAnimationList?.(names || [])
  }, [names, onAnimationList])

  useEffect(() => {
    const scene = model?.scene
    if (!scene) return

    const box = new THREE.Box3().setFromObject(scene)
    const size = new THREE.Vector3()
    const center = new THREE.Vector3()
    box.getSize(size)
    box.getCenter(center)

    const height = Math.max(size.y || 1, 0.001)
    const targetHeight = avatarConfig.targetHeight || 2.1
    const autoScale = targetHeight / height
    const minY = box.min.y
    const yOffset = -(minY * autoScale) + (avatarConfig.yOffset || 0)

    scene.position.set(-center.x, 0, -center.z)
    setTransform({ scale: autoScale, y: yOffset })
    onLoaded?.(true)
  }, [model, onLoaded])

  useEffect(() => {
    if (!actions || !names?.length) return

    const targetName = speaking
      ? (talkClip || idleClip)
      : listening
        ? (listenClip || idleClip)
        : idleClip

    if (!targetName || !actions[targetName]) return

    Object.values(actions).forEach((action) => {
      if (!action) return
      action.enabled = true
      action.fadeOut(0.2)
    })

    const target = actions[targetName]
    target.reset().setLoop(THREE.LoopRepeat, Infinity)
    target.fadeIn(0.25).play()

    return () => target.fadeOut(0.2)
  }, [actions, names, speaking, listening, idleClip, talkClip, listenClip])

  return (
    <group ref={group} position={[0, transform.y, 0]} scale={transform.scale}>
      <primitive object={model.scene} />
    </group>
  )
}

function Placeholder() {
  return (
    <mesh position={[0, 1.0, 0]}>
      <capsuleGeometry args={[0.35, 1.0, 8, 16]} />
      <meshStandardMaterial color="#6d7cff" metalness={0.2} roughness={0.4} />
    </mesh>
  )
}

async function verifyModel(path) {
  try {
    const res = await fetch(path, { method: 'GET', cache: 'no-store' })
    if (!res.ok) return false

    const ct = (res.headers.get('content-type') || '').toLowerCase()
    if (ct.includes('text/html')) return false

    const buf = await res.arrayBuffer()
    if (buf.byteLength < 4) return false

    const bytes = new Uint8Array(buf.slice(0, 4))
    const isGlb = bytes[0] === 0x67 && bytes[1] === 0x6c && bytes[2] === 0x54 && bytes[3] === 0x46
    const sample = new TextDecoder('utf-8').decode(buf.slice(0, 32)).trimStart()
    const isGltfJson = sample.startsWith('{')

    return isGlb || isGltfJson
  } catch {
    return false
  }
}

export default function AvatarScene({
  listening = false,
  speaking = false,
  statusType = 'info',
  clipOverrides = {},
  onAnimationList,
  reloadToken,
}) {
  const [modelStatus, setModelStatus] = useState('checking') // checking | valid | invalid
  const [gltfLoaded, setGltfLoaded] = useState(false)
  const modelUrl = useMemo(() => `${avatarConfig.modelPath}?v=${reloadToken || Date.now()}`, [reloadToken])

  useEffect(() => {
    let alive = true
    setModelStatus('checking')
    setGltfLoaded(false)

    verifyModel(avatarConfig.modelPath).then((ok) => {
      if (!alive) return
      setModelStatus(ok ? 'valid' : 'invalid')
    })
    return () => { alive = false }
  }, [reloadToken])

  const sceneClass = useMemo(() => {
    if (listening) return 'is-listening'
    if (speaking) return 'is-speaking'
    if (statusType === 'error') return 'is-alert'
    return 'is-idle'
  }, [listening, speaking, statusType])

  const showSpinner = modelStatus === 'checking' || (modelStatus === 'valid' && !gltfLoaded)

  return (
    <div className={`avatar-wrap ${sceneClass}`}>
      <div className="avatar-overlay-grid" aria-hidden="true" />
      <div className="avatar-overlay-frame" aria-hidden="true" />

      <Canvas camera={avatarConfig.camera || { position: [0, 1.4, 1.75], fov: 34 }}>
        <color attach="background" args={['#070b16']} />
        <ambientLight intensity={0.72} />
        <directionalLight intensity={1.35} position={[2.7, 3, 2]} color="#c4d3ff" />
        <pointLight intensity={0.6} position={[-2, 1.8, 1.6]} color="#55dfff" />
        <React.Suspense fallback={null}>
          {modelStatus === 'valid' ? (
            <Avatar
              modelUrl={modelUrl}
              speaking={speaking}
              listening={listening}
              clipOverrides={clipOverrides}
              onAnimationList={onAnimationList}
              onLoaded={setGltfLoaded}
            />
          ) : (
            <Placeholder />
          )}
        </React.Suspense>
        <Environment preset="city" />
      </Canvas>

      {showSpinner && (
        <div className="avatar-loader" role="status" aria-live="polite">
          <div className="spinner" />
          <span>Loading Joe…</span>
        </div>
      )}

      <div className="avatar-status-badge">
        <span className="dot" />
        {listening ? 'Listening' : speaking ? 'Speaking' : modelStatus === 'valid' ? 'Avatar online' : 'Avatar fallback'}
      </div>

      <div className="avatar-hint">
        {modelStatus === 'valid'
          ? (gltfLoaded ? 'Joe loaded' : 'Preparing avatar')
          : 'No valid avatar file yet — add /public/avatar/joe.glb'}
      </div>
    </div>
  )
}
