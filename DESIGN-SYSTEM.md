# Praxis design system

The [mark](assets/praxis-mark.svg) is an open book with a gold diamond above the fold. The pages represent an explanation and the learner’s own attempt. Preserve the clear gap between them at menu-bar size.

| Token | Value | Use |
|---|---|---|
| Ink | `#10253C` | Titles and laboratory surface |
| Teal | `#006D62` | Actions on light surfaces |
| Mint | `#52E1C5` | Motion path, focus and dark-surface accents |
| Gold | `#FFCA65` | Point of attention |
| Paper | `#F7F8F3` | Reading surface |

Use system type and plain verbs. Keep mode, recipient, activity and stop controls visible. Pair status colors with words. The moving companion retains a pointer tip for target accuracy. Use [Swift tokens](app/Sources/PraxisClient/UI/Theme.swift), [onboarding contrast tests](app/Tests/PraxisAppTests/OnboardingAccessibilityTests.swift) and [site styles](docs/style.css). The lab respects reduced motion and exposes trial results in a live region. Render screenshots with synthetic data only.
