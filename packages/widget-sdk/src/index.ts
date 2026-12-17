export const WIDGET_REF_SEPARATOR = '/' as const

export const WIDGET_SSR_MODES = ['ssr', 'client-only', 'ssr-required'] as const

export type WidgetSsrMode = (typeof WIDGET_SSR_MODES)[number]
