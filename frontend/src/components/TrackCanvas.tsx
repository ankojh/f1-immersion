import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import {
  colorForDriver,
  positionsAtTime,
  type TrackReplayIndex,
} from '../lib/trackReplay'
import type { TrackPathPoint } from '../types/locations'
import './TrackCanvas.css'

interface TrackCanvasProps {
  index: TrackReplayIndex
  timeMs: number
  driverColors?: Record<string, string>
  trackPath?: TrackPathPoint[]
  startFinish?: TrackPathPoint | null
}

interface PanZoomState {
  scale: number
  offsetX: number
  offsetY: number
}

type Projection = 'xy'

const PROJECTIONS: Array<{ id: Projection; label: string }> = [
  { id: 'xy', label: 'Top view x/y' },
]

function projectPoint(
  point: { x: number; y: number; z?: number },
  projection: Projection,
): { x: number; y: number } {
  void projection
  return { x: point.x, y: point.y }
}

function driverColor(driverNumber: number, driverColors?: Record<string, string>): string {
  return driverColors?.[String(driverNumber)] ?? colorForDriver(driverNumber)
}

function createNumberTexture(driverNumber: number): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 96
  canvas.height = 48
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.fillStyle = 'rgba(11, 15, 20, 0.72)'
    ctx.roundRect(12, 6, 72, 36, 10)
    ctx.fill()
    ctx.fillStyle = '#f9fafb'
    ctx.font = 'bold 24px system-ui, sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(String(driverNumber), 48, 25)
  }
  return new THREE.CanvasTexture(canvas)
}

function drawStartFinish2d(ctx: CanvasRenderingContext2D, cx: number, cy: number): void {
  const size = 18
  ctx.save()
  ctx.translate(cx - size / 2, cy - size / 2)
  for (let row = 0; row < 4; row += 1) {
    for (let col = 0; col < 4; col += 1) {
      ctx.fillStyle = (row + col) % 2 === 0 ? '#f9fafb' : '#111827'
      ctx.fillRect((col * size) / 4, (row * size) / 4, size / 4, size / 4)
    }
  }
  ctx.strokeStyle = '#f9fafb'
  ctx.strokeRect(0, 0, size, size)
  ctx.restore()
}

function projectionBounds(index: TrackReplayIndex, projection: Projection) {
  void projection
  const paddingX = Math.max(500, (index.bounds.maxX - index.bounds.minX) * 0.15)
  const paddingY = Math.max(500, (index.bounds.maxY - index.bounds.minY) * 0.15)
  return {
    minX: index.bounds.minX - paddingX,
    maxX: index.bounds.maxX + paddingX,
    minY: index.bounds.minY - paddingY,
    maxY: index.bounds.maxY + paddingY,
  }
}

function toCanvasCoords(
  point: { x: number; y: number },
  bounds: { minX: number; maxX: number; minY: number; maxY: number },
  width: number,
  height: number,
  panZoom: PanZoomState,
  padding = 32,
): { cx: number; cy: number } {
  const spanX = bounds.maxX - bounds.minX || 1
  const spanY = bounds.maxY - bounds.minY || 1
  const innerW = width - padding * 2
  const innerH = height - padding * 2
  const scale = Math.min(innerW / spanX, innerH / spanY)
  const offsetX = padding - bounds.minX * scale
  const offsetY = padding - bounds.minY * scale

  return {
    cx: (point.x * scale + offsetX) * panZoom.scale + panZoom.offsetX,
    cy: (height - (point.y * scale + offsetY)) * panZoom.scale + panZoom.offsetY,
  }
}

export function TrackCanvas({
  index,
  timeMs,
  driverColors,
  trackPath = [],
  startFinish,
}: TrackCanvasProps) {
  const containerRefs = useRef<Array<HTMLDivElement | null>>([])
  const canvasRefs = useRef<Array<HTMLCanvasElement | null>>([])
  const threeContainerRef = useRef<HTMLDivElement>(null)
  const cameraStateRef = useRef<{
    position: THREE.Vector3
    target: THREE.Vector3
  } | null>(null)
  const panZoomRef = useRef<PanZoomState>({ scale: 1, offsetX: 0, offsetY: 0 })
  const dragRef = useRef<{ x: number; y: number } | null>(null)

  useEffect(() => {
    const drawProjection = (projection: Projection, projectionIndex: number) => {
      const container = containerRefs.current[projectionIndex]
      const canvas = canvasRefs.current[projectionIndex]
      if (!container || !canvas) return

      const rect = container.getBoundingClientRect()
      const dpr = window.devicePixelRatio || 1
      const width = Math.max(320, Math.floor(rect.width))
      const height = Math.max(320, Math.floor(rect.height))

      canvas.width = width * dpr
      canvas.height = height * dpr
      canvas.style.width = `${width}px`
      canvas.style.height = `${height}px`

      const ctx = canvas.getContext('2d')
      if (!ctx) return

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.clearRect(0, 0, width, height)

      ctx.fillStyle = '#0b0f14'
      ctx.fillRect(0, 0, width, height)

      const bounds = projectionBounds(index, projection)
      const cars = positionsAtTime(index, timeMs)

      if (trackPath.length > 1) {
        ctx.lineJoin = 'round'
        ctx.lineCap = 'round'
        ctx.beginPath()
        trackPath.forEach((point, pointIndex) => {
          const { cx, cy } = toCanvasCoords(
            projectPoint(point, projection),
            bounds,
            width,
            height,
            panZoomRef.current,
          )
          if (pointIndex === 0) ctx.moveTo(cx, cy)
          else ctx.lineTo(cx, cy)
        })
        ctx.strokeStyle = '#f9fafb'
        ctx.lineWidth = 22 * panZoomRef.current.scale
        ctx.stroke()
        ctx.strokeStyle = '#0b0f14'
        ctx.lineWidth = 15 * panZoomRef.current.scale
        ctx.stroke()
      }

      if (startFinish) {
        const { cx, cy } = toCanvasCoords(
          projectPoint(startFinish, projection),
          bounds,
          width,
          height,
          panZoomRef.current,
        )
        drawStartFinish2d(ctx, cx, cy)
      }

      for (const car of cars) {
        const { cx, cy } = toCanvasCoords(
          projectPoint(car, projection),
          bounds,
          width,
          height,
          panZoomRef.current,
        )
        const color = driverColor(car.driverNumber, driverColors)

        ctx.beginPath()
        ctx.arc(cx, cy, 6, 0, Math.PI * 2)
        ctx.fillStyle = color
        ctx.fill()
        ctx.strokeStyle = '#0b0f14'
        ctx.lineWidth = 2
        ctx.stroke()

        ctx.fillStyle = '#f3f4f6'
        ctx.font = 'bold 10px system-ui, sans-serif'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(String(car.driverNumber), cx, cy + 1)
      }
    }

    const draw = () => {
      PROJECTIONS.forEach((projection, projectionIndex) => {
        drawProjection(projection.id, projectionIndex)
      })
    }

    draw()

    const observer = new ResizeObserver(draw)
    for (const container of containerRefs.current) {
      if (container) observer.observe(container)
    }
    const canvas = canvasRefs.current[0]
    if (!canvas) return () => observer.disconnect()

    const handlePointerDown = (event: PointerEvent) => {
      dragRef.current = { x: event.clientX, y: event.clientY }
      canvas.setPointerCapture(event.pointerId)
    }
    const handlePointerMove = (event: PointerEvent) => {
      const previous = dragRef.current
      if (!previous) return
      panZoomRef.current = {
        ...panZoomRef.current,
        offsetX: panZoomRef.current.offsetX + event.clientX - previous.x,
        offsetY: panZoomRef.current.offsetY + event.clientY - previous.y,
      }
      dragRef.current = { x: event.clientX, y: event.clientY }
      draw()
    }
    const handlePointerUp = (event: PointerEvent) => {
      dragRef.current = null
      canvas.releasePointerCapture(event.pointerId)
    }
    const handleWheel = (event: WheelEvent) => {
      event.preventDefault()
      const zoomFactor = event.deltaY < 0 ? 1.03 : 1 / 1.03
      const nextScale = Math.min(8, Math.max(0.25, panZoomRef.current.scale * zoomFactor))
      const rect = canvas.getBoundingClientRect()
      const mouseX = event.clientX - rect.left
      const mouseY = event.clientY - rect.top
      const ratio = nextScale / panZoomRef.current.scale
      panZoomRef.current = {
        scale: nextScale,
        offsetX: mouseX - (mouseX - panZoomRef.current.offsetX) * ratio,
        offsetY: mouseY - (mouseY - panZoomRef.current.offsetY) * ratio,
      }
      draw()
    }

    canvas.addEventListener('pointerdown', handlePointerDown)
    canvas.addEventListener('pointermove', handlePointerMove)
    canvas.addEventListener('pointerup', handlePointerUp)
    canvas.addEventListener('pointercancel', handlePointerUp)
    canvas.addEventListener('wheel', handleWheel, { passive: false })

    return () => {
      observer.disconnect()
      canvas.removeEventListener('pointerdown', handlePointerDown)
      canvas.removeEventListener('pointermove', handlePointerMove)
      canvas.removeEventListener('pointerup', handlePointerUp)
      canvas.removeEventListener('pointercancel', handlePointerUp)
      canvas.removeEventListener('wheel', handleWheel)
    }
  }, [index, timeMs, driverColors, trackPath, startFinish])

  useEffect(() => {
    const container = threeContainerRef.current
    if (!container) return

    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#0b0f14')

    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 50000)
    const cars = positionsAtTime(index, timeMs)
    const center = {
      x: (index.bounds.minX + index.bounds.maxX) / 2,
      y: (index.bounds.minY + index.bounds.maxY) / 2,
      z: (index.bounds.minZ + index.bounds.maxZ) / 2,
    }
    const spanX = index.bounds.maxX - index.bounds.minX || 1
    const spanY = index.bounds.maxY - index.bounds.minY || 1
    const spanZ = index.bounds.maxZ - index.bounds.minZ || 1
    const scale = 1_300 / Math.max(spanX, spanY, spanZ)
    const target = new THREE.Vector3(0, 0, 0)
    const toScenePosition = (point: { x: number; y: number; z: number }) =>
      new THREE.Vector3(
        (point.x - center.x) * scale,
        (point.z - center.z) * scale,
        (point.y - center.y) * scale,
      )

    const savedCameraState = cameraStateRef.current
    if (savedCameraState) {
      camera.position.copy(savedCameraState.position)
      camera.lookAt(savedCameraState.target)
    } else {
      camera.position.set(1_600, 1_300, 2_100)
      camera.lookAt(target)
    }

    const renderer = new THREE.WebGLRenderer({ antialias: true })
    renderer.setPixelRatio(window.devicePixelRatio || 1)
    container.appendChild(renderer.domElement)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.target.copy(savedCameraState?.target ?? target)
    controls.screenSpacePanning = true
    controls.enablePan = true
    controls.zoomToCursor = true
    controls.mouseButtons = {
      LEFT: THREE.MOUSE.PAN,
      MIDDLE: THREE.MOUSE.DOLLY,
      RIGHT: THREE.MOUSE.ROTATE,
    }
    controls.minDistance = 200
    controls.maxDistance = 10_000
    controls.update()

    const axes = new THREE.AxesHelper(500)
    scene.add(axes)

    const grid = new THREE.GridHelper(1_800, 18, '#374151', '#1f2937')
    scene.add(grid)

    if (trackPath.length > 1) {
      const roadPoints = trackPath.map(toScenePosition)
      const roadGeometry = new THREE.BufferGeometry().setFromPoints(roadPoints)
      const roadEdge = new THREE.Line(
        roadGeometry,
        new THREE.LineBasicMaterial({ color: '#f9fafb' }),
      )
      scene.add(roadEdge)
    }

    if (startFinish) {
      const marker = new THREE.Mesh(
        new THREE.BoxGeometry(70, 8, 70),
        new THREE.MeshBasicMaterial({ color: '#f9fafb' }),
      )
      marker.position.copy(toScenePosition(startFinish))
      marker.position.y += 12
      scene.add(marker)
    }

    for (const car of cars) {
      const material = new THREE.MeshBasicMaterial({
        color: driverColor(car.driverNumber, driverColors),
      })
      const marker = new THREE.Mesh(new THREE.SphereGeometry(12, 16, 16), material)
      marker.position.copy(toScenePosition(car))
      scene.add(marker)

      const label = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: createNumberTexture(car.driverNumber),
          transparent: true,
          depthTest: false,
        }),
      )
      label.position.set(marker.position.x, marker.position.y + 46, marker.position.z)
      label.scale.set(58, 29, 1)
      scene.add(label)
    }

    const resize = () => {
      const rect = container.getBoundingClientRect()
      const width = Math.max(320, Math.floor(rect.width))
      const height = Math.max(320, Math.floor(rect.height))
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    }

    let frameId = 0
    const animate = () => {
      controls.update()
      renderer.render(scene, camera)
      frameId = requestAnimationFrame(animate)
    }

    resize()
    animate()

    const observer = new ResizeObserver(resize)
    observer.observe(container)

    return () => {
      cameraStateRef.current = {
        position: camera.position.clone(),
        target: controls.target.clone(),
      }
      observer.disconnect()
      cancelAnimationFrame(frameId)
      controls.dispose()
      renderer.dispose()
      renderer.domElement.remove()
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh) {
          object.geometry.dispose()
          if (Array.isArray(object.material)) {
            object.material.forEach((material) => material.dispose())
          } else {
            object.material.dispose()
          }
        } else if (object instanceof THREE.Sprite) {
          object.material.map?.dispose()
          object.material.dispose()
        } else if (object instanceof THREE.Line) {
          object.geometry.dispose()
          if (Array.isArray(object.material)) {
            object.material.forEach((material) => material.dispose())
          } else {
            object.material.dispose()
          }
        }
      })
    }
  }, [index, timeMs, driverColors, trackPath, startFinish])

  return (
    <div className="track-views">
      <section className="track-canvas-panel track-canvas-panel-3d">
        <div className="track-canvas-label">3D view x/y/z</div>
        <div ref={threeContainerRef} className="track-canvas-wrap track-canvas-wrap-main" />
      </section>
      <div className="track-canvas-grid track-canvas-grid-single">
        {PROJECTIONS.map((projection, projectionIndex) => (
          <section className="track-canvas-panel" key={projection.id}>
            <div className="track-canvas-label">{projection.label}</div>
            <div
              ref={(node) => {
                containerRefs.current[projectionIndex] = node
              }}
              className="track-canvas-wrap track-canvas-wrap-small"
            >
              <canvas
                ref={(node) => {
                  canvasRefs.current[projectionIndex] = node
                }}
                className="track-canvas"
                aria-label={projection.label}
              />
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
