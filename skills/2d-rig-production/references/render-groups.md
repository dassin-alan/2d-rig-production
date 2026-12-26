# Render groups

Use these global groups in this order:

```text
render-back   → back hair, rear cloth, weapon-behind-body
render-middle → legs, torso, arms, stable silhouette
render-front  → hand paint-over, front cloth, face overlays, weapon-foreground only when art exists
```

Nested joints inherit transforms, but their DOM nesting does not establish global depth. Project every layer into one of the three global groups and use `zIndex` only inside the chosen group.

When `hand_front` or front cloth is missing, place the weapon behind the current silhouette and classify the result `SAFE_OCCLUSION_FALLBACK`.
