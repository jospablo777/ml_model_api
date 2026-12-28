// The model of our API, in the browser of the reader.
//
// tools.py writes its trees and the hours of 2011 and 2012 in ask_model.json. Each time that Quarto
// renders the article, it also compares these answers with the ones of the API.

export const SKIES = ["clear", "cloudy", "rain"];
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

// Each row of the data is an hour, and the first one is January 1, 2011 at 0:00. We count in UTC,
// because with the time zone of the reader some days would have 23 hours
const START = Date.UTC(2011, 0, 1);
const HOUR = 3_600_000;
export const rowOf = (time) => (time - START) / HOUR;
export const startOf = (row) => new Date(START + row * HOUR).toISOString().slice(0, 19);

// The same groups of app/services/explanations.py
const GROUPS = {
  hour: ["hour"],
  day: ["day_of_week", "is_working_day", "is_holiday"],
  temperature: ["temperature_c"],
  weather: ["weather_code", "humidity_percent", "wind_kmh"],
};
const NAMES = Object.keys(GROUPS);

export class Model {
  constructor(data) {
    Object.assign(this, data);
    // Which group has the input of each question. The year and the month don't have one
    this.groups = this.questions.map(([input]) =>
      NAMES.findIndex((name) => GROUPS[name].includes(input))
    );
  }

  // Reply to all the questions of the trees, like "is the hour greater than 6.5?"
  reply(inputs) {
    return this.questions.map(([input, limit]) => Number(inputs[input] > limit));
  }

  // Each tree has three questions, and the three replies choose one of its eight leaves
  count(replies) {
    const { trees, leaves } = this;
    let sum = 0;
    for (let tree = 0; tree < trees.length / 3; tree++) {
      const first = replies[trees[3 * tree]];
      const second = replies[trees[3 * tree + 1]];
      const third = replies[trees[3 * tree + 2]];
      sum += leaves[8 * tree + first + 2 * second + 4 * third];
    }
    return Math.exp(sum); // The model learned with logarithms, and we want bikes
  }

  predict(request) {
    const rentals = this.count(this.reply(this.inputs(request)));
    const [low, high] = this.errors;
    return {
      rentals,
      low: Math.max(0, Math.sqrt(rentals) + low) ** 2,
      high: (Math.sqrt(rentals) + high) ** 2,
    };
  }

  inputs({ starts_at, weather, temperature_c, humidity_percent, wind_kmh }) {
    const date = new Date(`${starts_at}Z`);
    const day_of_week = date.getUTCDay();
    const is_holiday = this.holidays.includes(starts_at.slice(0, 10));
    return {
      year: date.getUTCFullYear(),
      month: date.getUTCMonth() + 1,
      hour: date.getUTCHours(),
      day_of_week,
      is_working_day: day_of_week > 0 && day_of_week < 6 && !is_holiday,
      is_holiday,
      weather_code: SKIES.indexOf(weather) + 1,
      temperature_c,
      humidity_percent,
      wind_kmh,
    };
  }

  // What we would send to the API for an hour of the data, with its real weather or with another
  // one
  request(row, sky = "real", degrees = 0) {
    const { hours } = this;
    const request = {
      starts_at: startOf(row),
      weather: SKIES[hours.sky[row] - 1],
      temperature_c: Number((hours.temperature[row] + degrees).toFixed(1)),
      humidity_percent: hours.humidity[row],
      wind_kmh: hours.wind[row],
    };
    if (sky === "real" || sky === request.weather) return request;
    // The rain comes with humid air, so another sky brings its usual humidity and wind of the month
    return { ...request, weather: sky, ...this.usual[request.starts_at.slice(0, 7)][sky] };
  }

  // The rows from one to another that the data has. It lost some hours, like the ones of a
  // hurricane
  known(first, end) {
    return Array.from({ length: end - first }, (_, i) => first + i).filter((row) =>
      this.hours.sky[row]
    );
  }

  closest(row) {
    return this.known(0, this.hours.sky.length)
      .reduce((best, other) => (Math.abs(other - row) < Math.abs(best - row) ? other : best));
  }

  // The Shapley values of app/services/explanations.py
  explain(request) {
    const inputs = this.inputs(request);
    const { year, month } = inputs;
    const ours = this.reply(inputs);
    const others = this.known(rowOf(Date.UTC(year, month - 1)), rowOf(Date.UTC(year, month)))
      .map((row) => this.reply(this.inputs(this.request(row))));

    // For each combination of groups, the mean of the month with those groups copied from our hour.
    // Each combination is a number from 0 to 15, with one bit for each group
    const has = (groups, group) => (groups >> group) & 1;
    const means = Array.from({ length: 16 }, (_, groups) => {
      const copied = this.groups.map((group) => group >= 0 && has(groups, group));
      const mean = others.reduce(
        (sum, other) => sum + this.count(other.map((reply, i) => (copied[i] ? ours[i] : reply))),
        0,
      );
      return mean / others.length;
    });

    const contributions = NAMES.map((group, i) => {
      let bikes = 0;
      means.forEach((mean, groups) => {
        if (has(groups, i)) return;
        const before = NAMES.filter((_, other) => has(groups, other)).length;
        // The part of the 24 orders of arrival where these groups are the ones that came before
        bikes += (means[groups | (1 << i)] - mean) * [6, 2, 2, 6][before] / 24;
      });
      return { group, value: describe(request, inputs)[group], bikes };
    });
    contributions.sort((a, b) => Math.abs(b.bikes) - Math.abs(a.bikes));
    return { average_hour: means[0], contributions };
  }

  // What the tool shows: the day, hour by hour, and the explanation of the hour of the reader
  look({ row, sky, degrees }) {
    const midnight = row - (row % 24);
    const hours = this.known(midnight, midnight + 24).map((other) => {
      const request = this.request(other, sky, degrees);
      return {
        row: other,
        request,
        ...this.predict(request),
        with_real_weather: this.predict(this.request(other)).rentals,
        real: this.hours.rentals[other],
      };
    });
    const request = this.request(row, sky, degrees);
    return { request, hours, explanation: this.explain(request) };
  }
}

function describe({ starts_at, weather, temperature_c, humidity_percent, wind_kmh }, inputs) {
  const kind = inputs.is_holiday ? "holiday" : inputs.is_working_day ? "working day" : "weekend";
  return {
    hour: starts_at.slice(11, 16),
    day: `${WEEKDAYS[inputs.day_of_week]}, ${kind}`,
    temperature: `${temperature_c} °C`,
    weather: `${weather}, ${humidity_percent}% of humidity, wind of ${wind_kmh} km/h`,
  };
}
