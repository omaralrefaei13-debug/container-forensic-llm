# Prompt identification (SHA-256)

Each run records `prompt_sha256`, the SHA-256 of the **fully rendered prompt**:

    sha256( system_instruction + "\n" + user_message )

where `user_message` is the prompt template with that run's evidence document
substituted for `{evidence}`. Because the evidence differs per scenario and per
evidence variant (full vs. compact), the rendered-prompt hash differs across the
eight (scenario x variant) combinations. All runs use the same prompt **template**
(version v1); its hash below is the single stable identifier of the instruction.

## Prompt template (instruction only, version v1)

Files: `harness/prompts/v1_system.md` + `harness/prompts/v1_user.md`

    3af42f822bb0f3b9fa4899e548ff31b071973b66a4dc8f30aca4df4238913f34

## Rendered-prompt hashes (instruction + evidence), per run

Full evidence (`evidence/<run>.jsonl`) was given to the API models
(claude-sonnet-5-5, gpt-5.5, gemini-3.5-flash); the compact evidence
(`evidence/compact/<run>.jsonl`) was given to the local model (qwen2.5-3b).

| Scenario | Full evidence (API models) | Compact evidence (qwen2.5-3b) |
|----------|----------------------------|-------------------------------|
| s0-001 | `7676a613d9f70470a88a2433483bdbfca4aef24c4e4ebfe28e5c106ccde7ce3e` | `c487d95ad075d21d9fd8104b272062896ae6cd13dbc65031b904baaa041588af` |
| s1-001 | `4e83b08160add64cc7ff5616df6157d45ce6411697d8106edb84fc0be5e3732a` | `f07c715671991a51af87e2585aa4588bcc813be6e36010d831446938c0ec22d6` |
| s2-001 | `7b8251b0baf257bbc1033b26f332b811f03b14d39994d1b61934bc088e0dcf66` | `2f8ae384c5c0ec0b66522b9e36305e8a1ecfef3de7ca65924230029787a71175` |
| s3-001 | `75205ae07cc1256ff95a6a0f22c167034a9d3db45b2f52b9972ed2ef797205b0` | `c000fe6fd936bca20556895001965fe289344e5832bac5c8803a435077ae6430` |

These values are reproducible from the stored raw outputs
(`results/raw/<run>/<model>/rep*.json`, field `prompt_sha256`) and from the
template files above; the harness computes them in `harness/run.py`.
