import { useSyncExternalStore } from 'react'

let fsActive = false
const fsListeners = new Set<() => void>()

export const clusterFsSnapshot = (): boolean => fsActive

export const subscribeClusterFs = (listener: () => void): (() => void) => {
  fsListeners.add(listener)
  return () => {
    fsListeners.delete(listener)
  }
}

const applyFs = (active: boolean): void => {
  fsActive = active
  if (typeof document !== 'undefined') document.body.dataset.fs = active ? 'true' : 'false'
  fsListeners.forEach((listener) => listener())
}

export const toggleClusterFs = (): void => applyFs(!fsActive)
export const setClusterFs = (active: boolean): void => applyFs(active)

export interface ClusterCanvasCamState {
  k: number
  tx: number
  ty: number
  selectedId: string | null
  selectedName: string | null
}

export const EMPTY_CAM: ClusterCanvasCamState = {
  k: 1,
  tx: 0,
  ty: 0,
  selectedId: null,
  selectedName: null
}

let camState = EMPTY_CAM
const camListeners = new Set<() => void>()

export const clusterCamSnapshot = (): ClusterCanvasCamState => camState

export const subscribeClusterCam = (listener: () => void): (() => void) => {
  camListeners.add(listener)
  return () => {
    camListeners.delete(listener)
  }
}

export const publishClusterCam = (next: ClusterCanvasCamState): void => {
  if (
    camState.k === next.k &&
    camState.tx === next.tx &&
    camState.ty === next.ty &&
    camState.selectedId === next.selectedId &&
    camState.selectedName === next.selectedName
  ) {
    return
  }
  camState = next
  camListeners.forEach((listener) => listener())
}

export interface ClusterCamCommands {
  zoomBy: (factor: number) => void
  fit: () => void
  resetFocus: () => void
}

let camCommands: ClusterCamCommands | null = null

export const registerClusterCamCommands = (commands: ClusterCamCommands | null): void => {
  camCommands = commands
}

export const zoomClusterCamBy = (factor: number): void => camCommands?.zoomBy(factor)
export const fitClusterCam = (): void => camCommands?.fit()
export const resetClusterCamFocus = (): void => camCommands?.resetFocus()

export const useBodyFullscreen = (): boolean =>
  useSyncExternalStore(subscribeClusterFs, clusterFsSnapshot, () => false)
