/**
 * @file tokens.ts
 * @description Typed view of the canonical Arbora design tokens.
 * Generated from packages/design-tokens/tokens.json (DTCG 2025.10).
 * Do not edit by hand; run `pnpm tokens:generate` in the overstory repository.
 */

/** One design token: its light value and optional dark-theme override. */
export interface DesignToken {
  readonly light: string
  readonly dark?: string
}

/** Canonical token map: group, then token name, then theme values. */
export const designTokens = {
  color: {
    background: { light: '#e9ede5', dark: '#121c17' },
    foreground: { light: '#111111', dark: '#f1f5eb' },
    card: { light: '#f7f8f2', dark: '#1c2a22' },
    'card-foreground': { light: '#111111', dark: '#f1f5eb' },
    popover: { light: '#ffffff', dark: '#27372d' },
    'popover-foreground': { light: '#111111', dark: '#f1f5eb' },
    primary: { light: '#04bd88', dark: '#04bd88' },
    'primary-foreground': { light: '#16251a', dark: '#16251a' },
    secondary: { light: '#e6ebe1', dark: '#16231c' },
    'secondary-foreground': { light: '#111111', dark: '#d0dbcb' },
    muted: { light: '#e6ebe1', dark: '#16231c' },
    'muted-foreground': { light: '#111111', dark: '#aabaa5' },
    accent: { light: '#dde9d8', dark: '#314a35' },
    'accent-foreground': { light: '#111111', dark: '#e4eedc' },
    destructive: { light: '#963f37', dark: '#f0b0a6' },
    'destructive-foreground': { light: '#ffffff', dark: '#381914' },
    border: { light: '#c5cfc1', dark: '#405344' },
    input: { light: '#738170', dark: '#829680' },
    ring: { light: '#245f70', dark: '#9acfe1' },
    'chart-1': { light: '#3e634f', dark: '#adc99f' },
    'chart-2': { light: '#2a5c75', dark: '#a8d3e8' },
    'chart-3': { light: '#78520a', dark: '#edd08a' },
    'chart-4': { light: '#963f37', dark: '#f0b0a6' },
    'chart-5': { light: '#655946', dark: '#d6c8ae' },
    sugar: { light: '#f7f8f2', dark: '#1c2a22' },
    sidebar: { light: '#f7f8f2', dark: '#1c2a22' },
    'sidebar-foreground': { light: '#111111', dark: '#f1f5eb' },
    'sidebar-primary': { light: '#04bd88', dark: '#04bd88' },
    'sidebar-primary-foreground': { light: '#16251a', dark: '#16251a' },
    'sidebar-accent': { light: '#dde9d8', dark: '#314a35' },
    'sidebar-accent-foreground': { light: '#111111', dark: '#e4eedc' },
    'sidebar-border': { light: '#c5cfc1', dark: '#405344' },
    'sidebar-ring': { light: '#245f70', dark: '#9acfe1' },
    'pydantic-brand': { light: 'var(--primary)' },
    'surface-raised': { light: '#ffffff', dark: '#27372d' },
    'text-secondary': { light: '#111111', dark: '#d0dbcb' },
    'material-edge': { light: '#ffffff', dark: '#829680' },
    'atmosphere-sage': { light: '#b5c5ab', dark: '#243d2e' },
    'atmosphere-light': { light: '#faf3de', dark: '#343c29' },
    'glass-field-floor': { light: '#45685b', dark: '#152d25' },
    'glass-field-light': { light: '#fff9df', dark: '#627263' },
    'glass-field-blue': { light: '#87aaba', dark: '#324d60' },
    'glass-primary': { light: '#f7f8f2', dark: '#1c2a22' },
    'glass-reading': { light: '#ffffff', dark: '#1c2a22' },
    'glass-edge': { light: 'rgb(255 255 255 / 76%)', dark: 'rgb(213 234 216 / 30%)' },
    'glass-line': { light: 'rgb(55 82 68 / 24%)', dark: 'rgb(189 211 190 / 28%)' },
    'glass-muted': { light: '#111111', dark: '#e1ebdc' },
    'status-info': { light: '#2a5c75', dark: '#a8d3e8' },
    'status-info-surface': { light: '#e0edf2', dark: '#213c49' },
    'status-warning': { light: '#78520a', dark: '#edd08a' },
    'status-warning-surface': { light: '#f5eac8', dark: '#45391f' },
    'status-success': { light: '#346447', dark: '#b5d6a8' },
    'status-success-surface': { light: '#e0ecdd', dark: '#2b422d' },
    'status-danger-surface': { light: '#f6e2dd', dark: '#4a2c28' },
  },
  material: {
    'shell-alpha': { light: '32%', dark: '72%' },
    'glass-chrome': { light: 'rgb(247 248 242 / 82%)', dark: 'rgb(22 33 27 / 86%)' },
    'glass-secondary': { light: 'rgb(247 248 242 / 82%)', dark: 'rgb(22 33 27 / 86%)' },
    'glass-blur': { light: '16px' },
    'glass-control': { light: 'rgb(255 255 252 / 92%)', dark: 'rgb(35 55 44 / 94%)' },
    'button-neutral': { light: 'rgb(184 207 185 / 64%)', dark: 'rgb(61 86 66 / 88%)' },
    'button-neutral-hover': { light: 'rgb(173 201 177 / 78%)', dark: 'rgb(67 94 72 / 92%)' },
    'button-neutral-active': { light: 'rgb(159 191 164 / 84%)', dark: 'rgb(73 101 78 / 96%)' },
    'button-neutral-foreground': { light: '#111111', dark: '#f1f5eb' },
    'button-primary': { light: 'rgb(4 189 136 / 96%)', dark: 'rgb(4 189 136 / 96%)' },
    'button-primary-hover': { light: 'rgb(3 170 122 / 98%)', dark: 'rgb(20 205 152 / 98%)' },
  },
  shadow: {
    'material-shadow': {
      light: '0 2px 8px rgb(31 42 36 / 6%), inset 0 1px 0 rgb(255 255 255 / 80%)',
      dark: '0 2px 8px rgb(0 0 0 / 16%), inset 0 1px 0 rgb(241 245 235 / 8%)',
    },
    'glass-shadow': {
      light: '0 1px 2px rgb(30 52 41 / 8%), 0 4px 16px rgb(30 52 41 / 6%)',
      dark: '0 1px 2px rgb(0 8 4 / 30%), 0 4px 16px rgb(0 8 4 / 20%)',
    },
    'elevation-0': { light: 'none' },
    'elevation-1': { light: '0 1px 2px rgb(20 32 26 / 8%)' },
    'elevation-2': { light: '0 4px 12px rgb(20 32 26 / 10%), 0 1px 2px rgb(20 32 26 / 6%)' },
    'elevation-3': { light: '0 16px 40px rgb(20 32 26 / 16%), 0 2px 6px rgb(20 32 26 / 8%)' },
  },
  typography: {
    'text-meta': { light: '0.75rem' },
    'text-meta-leading': { light: '1rem' },
    'text-ui': { light: '0.875rem' },
    'text-ui-leading': { light: '1.25rem' },
    'text-body': { light: '1rem' },
    'text-body-leading': { light: '1.5rem' },
    'text-title': { light: '1.125rem' },
    'text-title-leading': { light: '1.5rem' },
    'text-heading': { light: '1.375rem' },
    'text-heading-leading': { light: '1.75rem' },
    'text-display': { light: '1.75rem' },
    'text-display-leading': { light: '2.25rem' },
    'measure-reading': { light: '72ch' },
  },
  spacing: {
    'space-1': { light: '0.25rem' },
    'space-2': { light: '0.5rem' },
    'space-3': { light: '0.75rem' },
    'space-4': { light: '1rem' },
    'space-6': { light: '1.5rem' },
    'space-8': { light: '2rem' },
    'target-min': { light: '1.5rem' },
    'target-comfortable': { light: '2.75rem' },
    'control-height': { light: '2.25rem' },
    'record-height': { light: '3.25rem' },
    'panel-padding': { light: '0.75rem' },
  },
  radius: {
    radius: { light: '0.75rem' },
    'radius-control': { light: '0.5rem' },
    'radius-surface': { light: '0.75rem' },
    'radius-chrome': { light: '1rem' },
  },
  motion: {
    'motion-fast': { light: '150ms' },
    'motion-context': { light: '180ms' },
    'motion-panel': { light: '220ms' },
    'motion-exit': { light: '160ms' },
    'motion-ease': { light: 'cubic-bezier(0.2, 0, 0, 1)' },
    'motion-ease-enter': { light: 'cubic-bezier(0, 0, 0, 1)' },
    'motion-ease-exit': { light: 'cubic-bezier(0.3, 0, 1, 1)' },
  },
} as const

export type DesignTokenGroup = keyof typeof designTokens

/** CSS custom properties for one theme, keyed by full custom property name. */
export function cssCustomProperties(theme: 'light' | 'dark'): Record<string, string> {
  const properties: Record<string, string> = {}
  for (const group of Object.values(designTokens)) {
    const tokens: Record<string, DesignToken> = group
    for (const [name, token] of Object.entries(tokens)) {
      const value = theme === 'dark' ? token.dark : token.light
      if (value !== undefined) properties[`--${name}`] = value
    }
  }
  return properties
}
