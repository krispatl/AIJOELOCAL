export const avatarConfig = {
  modelPath: '/avatar/joe.glb',

  // Stage sizing / framing
  targetHeight: 1.35,
  yOffset: -0.65,
  camera: {
    position: [0, 1.2, 2.35],
    fov: 30,
  },

  // Preferred animation names (falls back automatically if not found)
  idleAnimation: 'Idle',
  talkAnimation: 'Talking',
  listenAnimation: 'Listening',
}
