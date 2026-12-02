# Generate Variants from one source per Shape

The Baseline ships many numbered Variants of the same Window that are near-copies (e.g. `BuffWindow` 0–17 fall into just three Shapes: 200×712, 150×712 and 104×395). Spin edited every copy by hand, which is part of why it fell behind the client. Veeshan UI keeps one hand-written source per Shape and has a generator produce every numbered Variant file at build time. Windows with only one Variant stay hand-written XML.

## Consequences

- Never edit a generated Variant file in `dist/` directly. Edit its Shape source instead.
- When Daybreak adds a Variant number or changes which number maps to which Shape, update the generator's mapping and nothing else.
