//! A synthetic, loss-limited solar study room. Exact integers in Wh.
//! Changes to the case generator or rubric require a new notebook schema.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

#[derive(Copy, Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Concept {
    Load,
    Sun,
    Storage,
    Balance,
    Design,
}
use Concept::*;
pub const ORDER: [Concept; 5] = [Load, Sun, Storage, Balance, Design];

impl Concept {
    pub fn requires(self) -> &'static [Self] {
        match self {
            Load | Sun => &[],
            Storage => &[Sun],
            Balance => &[Load, Storage],
            Design => &[Balance],
        }
    }

    pub fn card(self) -> Value {
        let (title, field, hint, model, question, project) = match self {
            Load => (
                "Energy demand",
                "Physics",
                "Find the energy of one light over the whole evening. How many lights share that schedule?",
                "Demand in Wh equals the number of lights × watts per light × hours on. Power is constant.",
                "How much energy do all the lights need tonight?",
                "Sketch a schedule that cuts demand without removing any lights.",
            ),
            Sun => (
                "Solar yield",
                "Earth science",
                "One peak sun hour is one hour at rated power. Start with a single panel.",
                "Daily yield in Wh equals panels × watts per panel × peak sun hours. The scenario uses an ideal array.",
                "How much energy will the array collect today?",
                "Design a comparison that isolates the effect of cloud cover.",
            ),
            Storage => (
                "Storage losses",
                "Mathematics",
                "Which part of the collected energy survives storage? Express the retained percentage as a fraction.",
                "Delivered energy equals collected Wh × retained percentage ÷ 100. The battery has sufficient capacity.",
                "How much energy can the battery deliver tonight?",
                "Draw the energy flow. Where did the missing energy go?",
            ),
            Balance => (
                "Energy budget",
                "Systems thinking",
                "Compare delivered energy and demand in the same units. A surplus needs no grid energy.",
                "Grid backup in Wh equals max(0, demand − delivered energy). There are no other loads or reserves.",
                "How much backup energy will the room need?",
                "Propose two ways to close a shortfall. What would each cost the learners?",
            ),
            Design => (
                "Solar design",
                "Engineering",
                "Find what one panel can deliver after storage. Could one fewer panel still meet demand?",
                "Divide demand by the delivered energy per panel. Round up to whole panels. This is a one-day model with no reserve.",
                "What is the fewest panels that can power the room?",
                "Write a design brief. Show why one fewer panel fails, then name a weather risk and a fallback.",
            ),
        };
        json!({"id":self,"title":title,"field":field,"requires":self.requires(),"hint":hint,"model":model,
               "question":question,"project":project,"source":format!("solar-v1/{self:?}")})
    }

    /// A plausible hypothesis for the learner to check, never a diagnosed trait.
    pub fn probe(self, trial: &Value, estimate: u32, answer: u32) -> Option<&'static str> {
        let input = |i: usize| trial["factors"][i]["value"].as_u64().unwrap() as u32;
        if estimate == answer {
            return None;
        }
        match self {
            Load | Sun if estimate == input(0) * input(1) => {
                Some("Your number matches the total power in watts. How does time change the units?")
            }
            Load | Sun if estimate == input(1) * input(2) => {
                Some("That matches one device. Which input counts the devices?")
            }
            Storage if estimate == input(0) - answer => {
                Some("That matches the energy lost. Which percentage remains available?")
            }
            Balance if estimate == input(0).abs_diff(input(1)) => {
                Some("That matches the surplus. When would you need backup?")
            }
            Design if estimate + 1 == answer => {
                Some("Could rounding down leave a gap? Compare your array’s output with the full evening demand.")
            }
            _ => None,
        }
    }

    pub fn trial(self, case: usize) -> (Value, u32, Value) {
        let i = (case - 1) as u32;
        let site = [
            "Reading room",
            "Robotics lab",
            "Design workshop",
            "Night library",
            "Music studio",
        ][i as usize % 5];
        let lights = 12 + 2 * (i % 9);
        let watts = [20, 15, 25, 30][i as usize % 4];
        let hours = 5 + (i * 2 % 5);
        let panels = 2 + i % 3;
        let rating = 100 + (i * 50 % 200);
        let sun = 3 + (i * 3 % 5);
        let retained = 80 + (i * 10 % 20);
        let demand = lights * watts * hours;
        let yield_wh = panels * rating * sun;
        let each = rating * sun * retained / 100;
        let delivered = panels * each;
        // Vary exactly one input while keeping the displayed case fixed.
        let (variable, base, step, input_unit) = match self {
            Load => ("Time on", hours, 1, "h"),
            Sun | Design => ("Peak sun", sun, 1, "h"),
            Storage => ("Retained", retained, 5, "%"),
            Balance => ("Available", delivered, 200, "Wh"),
        };
        let solve = |x| match self {
            Load => lights * watts * x,
            Sun => panels * rating * x,
            Storage => yield_wh * x / 100,
            Balance => demand.saturating_sub(x),
            Design => demand.div_ceil(rating * x * retained / 100),
        };
        let answer = solve(base);
        let sweep: Vec<_> = (0..5)
            .map(|n| {
                let x = base - 2 * step + n * step;
                json!([x, solve(x)])
            })
            .collect();
        let experiment = json!({"label":variable,"unit":input_unit,"points":sweep});
        let mut factors = Vec::new();
        let mut add = |label, number, unit| factors.push(json!({"label":label,"value":number,"unit":unit}));
        match self {
            Load | Design => {
                add("Lights", lights, "");
                add("Each light", watts, "W");
                add("Time on", hours, "h");
            }
            Storage => add("Collected", yield_wh, "Wh"),
            Balance => {
                add("Demand", demand, "Wh");
                add("Available", delivered, "Wh");
            }
            Sun => add("Panels", panels, ""),
        }
        if matches!(self, Sun | Design) {
            add("Each panel", rating, "W");
            add("Peak sun", sun, "h");
        }
        if matches!(self, Storage | Design) {
            add("Retained", retained, "%");
        }
        let unit = if self == Design { "panels" } else { "Wh" };
        (
            json!({"case":case,"site":site,"factors":factors,"unit":unit}),
            answer,
            experiment,
        )
    }
}
