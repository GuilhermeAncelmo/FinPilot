import { createAuthClient } from '@neon/auth';
import { BetterAuthVanillaAdapter } from '@neon/auth/vanilla';

export const authClient = createAuthClient(`${window.location.origin}/neondb/auth`, {
  adapter: BetterAuthVanillaAdapter({ fetchOptions: { credentials: 'include' } }),
});
