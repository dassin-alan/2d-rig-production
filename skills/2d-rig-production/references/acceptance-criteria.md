# Acceptance criteria

The verifier captures evidence at idle start, breath peak, weapon start, weapon peak, weapon recovery, and loop end in both HTTP and `file://` modes.

A formal pass requires:

- No browser console or page errors.
- All active layers load and report valid natural dimensions.
- Animation transforms advance while playing.
- Pause freezes transforms and resume advances them again.
- Weapon preview changes the weapon transform when present.
- Screenshots and logs are written to the report directory.
- `SAFE_OCCLUSION_FALLBACK` is shown as a warning, never as final occlusion.

Human review remains mandatory for painterly seams, facial fidelity, and whether weapon/cloth screenshots visually intersect.
