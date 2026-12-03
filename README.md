# Flow Bengaluru

Flow Bengaluru is a prototype for understanding traffic congestion and helping people respond to it. One shared traffic picture supports two clearly separated experiences:

- **For everyone** — check congestion and compare illustrative corridor options for a sample journey.
- **City operations** — find bottlenecks, inspect estimated queues, and review possible interventions.

The project is intended to grow into a streaming application using new traffic data on an existing Confluent environment. The current prototype runs locally on deterministic synthetic data. It does not use live Bengaluru traffic feeds and does not control traffic signals.

## The problem this app explores

Traffic problems affect people differently. A resident wants to know which areas are moving slowly and whether another corridor may be a better choice. An operations team needs to locate the bottleneck, understand the queue, and decide which response is worth reviewing.

Flow Bengaluru aims to connect those needs:

1. Collect observations about road segments, incidents, and traffic conditions.
2. Build a current view of congestion and flow.
3. Make bottlenecks visible on a city overview.
4. Suggest possible actions and show the observations behind each suggestion.
5. Compare later traffic conditions to understand whether the situation changed.

Recommendations should be explainable. An official should be able to see the observed speed, estimated queue, traffic volume, and rule or model behind a suggestion.

## Screenshots

The screenshots show both app experiences with synthetic demo traffic.

### For everyone

![Public traffic overview](screenshots/public-overview.png)

![Public corridor conditions](screenshots/public-corridor-table.png)

### City operations

![City operations bottleneck dashboard and response options](screenshots/city-operations-overview.png)

![City operations corridor conditions](screenshots/city-operations-corridor-table.png)

## Confluent Stream Lineage

The deployed synthetic pipeline publishes road-segment observations to `traffic_speed_observations`, processes them with the `traffic-smoother-feed-segment-state` Flink statement, and writes current segment state to `traffic_segment_state`. The screenshot below shows this source-to-sink path in Confluent Cloud Stream Lineage.

![Confluent Stream Lineage from traffic observations through Flink to segment state](screenshots/confluent-stream-lineage.png)

## Choose a view

The prominent view selector near the top of the app switches between two audiences. Both views use the same traffic snapshot, and advancing the demo interval updates both.

### For everyone

The public view helps residents and visitors answer:

- Which monitored areas are moving slowly?
- Which corridors may need extra travel time?
- How do sample journey options compare in this demo snapshot?

It includes a schematic corridor overview, busy-area summary, and sample route comparison. The route comparison is a prototype, not turn-by-turn navigation. It uses a small set of predefined corridor sequences and simulated values.

### City operations

The operations view is intended for government and traffic operations teams. It helps them answer:

- Which monitored segments are most congested?
- What speed, estimated queue, and traffic volume are associated with each segment?
- What action could an operator review first?

The current prototype applies simple rules to every heavy or severe segment. Each bottleneck card shows its current speed and estimated queue, whether speed is worsening or improving since the prior simulated interval, and nearby monitored segments to watch for possible spillback. It offers three options to review: coordinate signal timing with downstream capacity, check incident or lane-blockage reports, and assess a managed diversion after checking alternate-corridor capacity. KR Puram gets a merge-flow-specific option. These are prompts for human review; the app does not send commands to field equipment, and nearby-segment context is not a measured impact.

A future version can rank bottlenecks by severity, persistence, queue estimate, and upstream/downstream context. Each recommendation should include its reason and supporting observations. A what-if view could compare candidate actions, but impact estimates should be labeled as simulations until validated against real outcomes.

## Run locally

Requirements: Python 3.11 or newer. The prototype uses only the Python standard library.

From the project directory, run:

    python traffic_app.py

Then open http://127.0.0.1:8002 in a browser.

On Windows PowerShell:

    py traffic_app.py

Optional settings:

    python traffic_app.py --host 127.0.0.1 --port 8002 --seed 7 --start-hour 8

- --host chooses the local bind address.
- --port chooses the web server port.
- --seed changes the deterministic synthetic traffic pattern.
- --start-hour chooses the starting hour for the simulated day.

Use **Advance 5 min** to move to the next simulated interval.

## What the prototype calculates

For each monitored corridor, the local simulator creates:

- Average speed in kilometers per hour.
- Estimated traffic flow in vehicles per hour.
- Estimated queue length.
- A condition label: clear, moving, heavy, or severe.

Summary cards and operator suggestions are calculated from those generated values. Sample journey comparisons estimate duration from synthetic segment speeds and predefined corridor sequences.

The schematic map uses approximate screen positions to show relationships between sample segments. It is not a geographic map and should not be used for navigation.

## Data and safety boundaries

**All traffic values are synthetic.** Corridor names provide context, but speeds, queues, and vehicle volumes do not describe actual Bengaluru conditions. The simulated timestamp is not live.

Do not use the current route comparisons for travel decisions or the operator suggestions for real traffic control. A real deployment would need validated data, local operating procedures, impact measurement, and review by authorized traffic personnel. The app is designed to support human decisions, not automatically change signal plans.

No real passenger, driver, vehicle, or location data is included.

## Confluent pipeline and future architecture

A synthetic producer now publishes Avro road-segment observations to the existing Confluent cluster. Flink classifies each observation and writes the latest state for each segment. The local web app still uses its local simulator; it is not yet consuming the Confluent serving topic. No live Bengaluru feed or managed source connector is connected, and credentials must not be added to source files.

A possible streaming design:

```mermaid
flowchart LR
  subgraph Sources["Potential traffic sources"]
    Sensors["Road sensors and probe speeds"]
    Counts["Traffic counts"]
    Incidents["Incidents and road works"]
    Signals["Signal state, where available"]
  end

  subgraph Confluent["Confluent Cloud"]
    SpeedTopic[("traffic_speed_observations")]
    CountTopic[("traffic_counts")]
    IncidentTopic[("traffic_incidents")]
    SignalTopic[("traffic_signal_state")]
    Flink["Flink SQL: normalize events and build segment windows"]
    StateTopic[("traffic_segment_state")]
    Features[("traffic_segment_features")]
    Model["Short-horizon congestion forecast"]
    PredictionTopic[("traffic_predictions")]
    Rules["Flink: explainable recommendation rules"]
    RecommendationTopic[("traffic_recommendations")]
  end

  Sensors --> SpeedTopic
  Counts --> CountTopic
  Incidents --> IncidentTopic
  Signals --> SignalTopic
  SpeedTopic --> Flink
  CountTopic --> Flink
  IncidentTopic --> Flink
  SignalTopic --> Flink
  Flink --> StateTopic
  Flink --> Features
  Features --> Model
  Model --> PredictionTopic
  StateTopic --> Rules
  IncidentTopic --> Rules
  PredictionTopic --> Rules
  Rules --> RecommendationTopic

  StateTopic --> App["Traffic app API"]
  PredictionTopic --> App
  RecommendationTopic --> App
  App --> Public["For everyone"]
  App --> Officials["City operations"]
```

The first two topics and the Flink source-to-state pipeline shown above are deployed. The other sources, prediction and recommendation topics, model, and app integration are planned.


1. **Sources:** Road sensor or probe speed observations, traffic counts, incident and road-work reports, and signal state where available.
2. **Kafka topics:** Keep raw observations and incidents in separate topics with stable road-segment identifiers and event timestamps.
3. **Flink processing:** Normalize observations, combine recent readings into segment-level traffic state, calculate queue and congestion indicators, and flag sudden changes.
4. **Prediction:** Start with an explainable baseline. Later, train and evaluate a short-horizon model to estimate speed or queue growth. Publish predictions separately from observed measurements.
5. **Recommendations:** Generate candidate actions with supporting evidence, reason, and confidence. Keep model predictions distinct from confirmed events.
6. **App views:** Serve a shared current-state API to public and operations modes, with audience-appropriate detail.

A useful first data contract would include road segment ID, observation time, average speed, vehicle count, estimated queue, incident type and status, and signal state where those fields are available and trustworthy. Final schemas should follow the actual sources selected.

## Current project status

### In the local prototype

- Prominent view selector for public and city operations modes.
- Synthetic corridor conditions and schematic map.
- Sample journey comparisons using synthetic values.
- Rule-based recommendations for every heavy or severe bottleneck, with trend, nearby-segment context, and three response options.
- Controllable demo clock and random seed.

### Not implemented yet

- Live traffic, incident, road-work, or signal feeds.
- Connecting the local app to `traffic_segment_state` through Lightning Tables.
- A trained or evaluated machine-learning model.
- Accurate geographic routing, turn-by-turn directions, or live ETAs.
- Authentication, government user roles, or production deployment.
- Real-world validation of recommendation impact.

## Project files

- traffic_app.py — local simulator and small HTTP server.
- static/index.html — public and operations views.
- static/app.js — map, journey comparison, and dashboard rendering.
- static/styles.css — application styles.

## Contributing

Keep synthetic data clearly labeled. Do not add credentials, personal data, or real traffic claims to the repository. Before adding a data source, document its owner, update cadence, geographic coverage, permitted use, and which fields it can reliably supply.
