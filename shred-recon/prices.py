"""USD per 1M tokens: (input, cached input, output incl. reasoning). Read from the vendors' price pages.
gpt-6.3-astra: developers.openai.com/api/docs/pricing, standard tier, read 2026-12-20; requests above 272K input tokens
are billed at the long-context rate (16.00 / 0.80 / 60.00) for the whole request.
gemini-4-argon: aistudio.google.com/docs/pricing as of 2026-12-01. deepseek-v4-pro: CNY 9 / 0.30 / 27 per 1M at peak,
half off-peak; converted at 7.1 CNY/USD and charged here at the PEAK rate, so the figure is an upper bound.
claude-fable-5-2 over the API: 8.00 / 0.20 cache read / 40.00, cache writes 1.25x input (computed in run.py; price as
recorded in poker-table on 2026-11-17). The claude-sub / claude-code side runs go through a Claude subscription: nothing
is billed per token and the CLI's own API-equivalent estimate is recorded instead."""
PRICES = {
    "grok-4.7": (2.00, 0.50, 6.00),   # api.x.ai/v1/language-models, read 2026-12-20 (image input billed like text)
    "gpt-6.3-astra": (8.00, 0.40, 40.00),
    "gemini-4-argon": (4.00, 0.20, 20.00),
    "deepseek-v4-pro": (9.0 / 7.1, 0.30 / 7.1, 27.0 / 7.1),
}
LONG = {"gpt-6.3-astra": (272_000, (16.00, 0.80, 60.00))}


def cost(model, inp, cached, out):
    p = PRICES[model]
    if model in LONG and inp > LONG[model][0]: p = LONG[model][1]
    return ((inp - cached) * p[0] + cached * p[1] + out * p[2]) / 1e6
