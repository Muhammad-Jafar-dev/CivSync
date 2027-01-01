import type { Coordinates } from '../types/workflow'

// A device fix is not the complaint location until the citizen explicitly uses it.
export type DeviceLocation = { point: Coordinates; accuracy: number }
export type LocationResult =
  | { ok: true; location: DeviceLocation }
  | { ok: false; message: string }

export const GEOLOCATION_OPTIONS: PositionOptions = {
  enableHighAccuracy: true, timeout: 12000, maximumAge: 0,
}

export function validDeviceLocation(latitude: number, longitude: number, accuracy: number): DeviceLocation | null {
  if (!Number.isFinite(latitude) || Math.abs(latitude) > 90
    || !Number.isFinite(longitude) || Math.abs(longitude) > 180
    || !Number.isFinite(accuracy) || accuracy < 0) return null
  return { point: { lat: latitude, lng: longitude }, accuracy }
}

export function locationErrorMessage(code: number): string {
  if (code === 1) return 'Location permission was denied. You can still select the issue location on the map.'
  if (code === 3) return 'Finding your location timed out. Try again or select the issue location on the map.'
  return 'Your current location is unavailable. You can still select the issue location on the map.'
}

export function requestDeviceLocation(geolocation?: Pick<Geolocation, 'getCurrentPosition'>): Promise<LocationResult> {
  if (!geolocation) return Promise.resolve({ ok: false, message: 'This browser does not support location access here. Select the issue location on the map.' })
  return new Promise(resolve => {
    try {
      geolocation.getCurrentPosition(
        position => {
          const { latitude, longitude, accuracy } = position.coords
          const location = validDeviceLocation(latitude, longitude, accuracy)
          resolve(location ? { ok: true, location } : { ok: false, message: locationErrorMessage(2) })
        },
        error => resolve({ ok: false, message: locationErrorMessage(error.code) }),
        GEOLOCATION_OPTIONS,
      )
    } catch {
      resolve({ ok: false, message: locationErrorMessage(2) })
    }
  })
}
