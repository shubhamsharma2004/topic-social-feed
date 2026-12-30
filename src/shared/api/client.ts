const REQUEST_TIMEOUT_MS = 35_000

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type Params = Record<string, string | number | undefined>

/** GET a JSON resource from our own backend, turning every failure into an ApiError. */
export async function apiGet<T>(path: string, params: Params, signal?: AbortSignal): Promise<T> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) query.set(key, String(value))
  }

  const timeout = AbortSignal.timeout(REQUEST_TIMEOUT_MS)
  let response: Response
  try {
    response = await fetch(`/api/v1${path}?${query}`, {
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError(
      timeout.aborted
        ? 'The search took too long. Try again.'
        : 'Could not connect. Check your internet connection and try again.',
      0,
    )
  }

  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const message = (body as { error?: { message?: string } } | null)?.error?.message
    throw new ApiError(message ?? 'Something went wrong. Try again.', response.status)
  }
  return body as T
}
