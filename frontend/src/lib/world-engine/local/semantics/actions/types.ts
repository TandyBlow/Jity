/** Public types for the action-family semantics handlers.
 *
 * The handlers replace one model task each (action / targets / reaction) and
 * keep the controller's wire shapes untouched: inputs are the declared call
 * inputs the scheduler already sends, values are exactly what
 * structured-output.ts validates. Evidence rides alongside the value instead
 * of being smuggled into it, so the controller never sees a non-contract
 * field.
 *
 * `fallback` has one meaning here: the returned value did NOT come from an
 * accepted model answer. `source` says what produced it instead:
 *   model    — the last accepted model output (possibly normalized)
 *   program  — a rule from this module (frozen player command, scene scope,
 *              protagonist reaction floor)
 *   fallback — the model was asked but no answer passed the checks
 */
import type { Id, Json, WorldState } from '../../../types';
import type { ActionScene, SceneCharacter } from './scene';

export type ActionTask = 'action' | 'targets' | 'reaction';

export type ActionIssueCode =
  // input / scope
  | 'actor_unknown'
  | 'actor_out_of_scene'
  | 'protagonist_command'
  | 'protagonist_no_input'
  | 'protagonist_command_consumed'
  | 'protagonist_autonomy'
  | 'protagonist_reaction_minimal'
  | 'protagonist_reaction_model'
  // action value
  | 'model_skip'
  | 'action_too_long'
  | 'action_is_task_goal'
  | 'action_first_person'
  | 'first_person_rewritten'
  | 'npc_repeats_player'
  | 'npc_quotes_player'
  | 'attribution_swap'
  | 'absent_character_in_action'
  | 'absent_item_in_action'
  // targets value
  | 'no_visible_candidates'
  | 'target_unknown'
  | 'target_self'
  | 'target_duplicate'
  | 'target_absent'
  | 'target_not_character'
  | 'targets_capped'
  | 'absent_character_named'
  | 'anaphora_present'
  | 'empty_targets'
  // micro targets port
  | 'micro_targets'
  | 'micro_rejected'
  | 'micro_abstained'
  | 'micro_failed'
  | 'rule_targets_kept'
  | 'template_action'
  | 'space_action'
  | 'template_failed'
  | 'action_abstained'
  | 'micro_reaction'
  | 'micro_reaction_rejected'
  // reaction value
  | 'reaction_too_long'
  | 'reaction_echoes_source'
  | 'reaction_quotes_source'
  | 'reaction_acts_for_source'
  | 'reaction_acts_for_protagonist'
  | 'reaction_first_person'
  | 'reaction_invents_character'
  | 'reaction_mentions_absent_item'
  | 'reaction_member_absent'
  | 'reaction_empty'
  | 'reaction_goal_copy'
  // generation plumbing
  | 'repair_requested'
  | 'repair_failed'
  | 'decode_failure'
  | 'model_failure';

export interface ActionIssue {
  code: ActionIssueCode;
  severity: 'info' | 'warn' | 'error';
  message: string;
  entityId?: Id;
  detail?: string;
}

export interface ActionCallEvidence {
  task: ActionTask;
  key: string;
  attempt: number;
  promptChars: number;
  raw: string;
  elapsedMs: number;
  decoded: boolean;
  error?: string;
  /** Present only when options.capturePrompts is on (archives, probes). */
  prompt?: string;
}

export interface HandlerResult {
  task: ActionTask;
  key: string;
  /** Codec-valid value: {kind:'act'|'skip'} | {targets:[...]} | reaction text. */
  value: Json;
  source: 'model' | 'program' | 'fallback' | 'micro';
  fallback: boolean;
  elapsedMs: number;
  /** Model calls actually made, including the failed repair attempt. */
  attempts: number;
  raw: string;
  issues: ActionIssue[];
  calls: ActionCallEvidence[];
}

export interface ActionSpaceHistoryEntry {
  text: string;
  verb: string;
  objectId?: Id;
  targetId?: Id;
  locationId?: Id;
  taskId?: Id | null;
  planStage?: string;
  /** Last settled outcome for this action; bad outcomes strengthen the novelty penalty. */
  outcome?: string;
}

export interface ActionSpaceHistory {
  get(actorId: Id): ActionSpaceHistoryEntry[];
  push(actorId: Id, entry: ActionSpaceHistoryEntry): void;
  recordOutcome?(actorId: Id, outcome: string): void;
}

export interface ActionHandlerOptions {
  /** Calls per task: 1 = no repair retry, 2 = generation + one repair. */
  attempts?: number;
  temperature?: number;
  repairTemperature?: number;
  seed?: number;
  timeoutMs?: number;
  maxTokens?: Partial<Record<ActionTask, number>>;
  /** Constrained decoding on/off (the codec validates either way). */
  jsonSchema?: 'on' | 'off';
  maxActionChars?: number;
  maxReactionChars?: number;
  maxTargets?: number;
  /** Off-screen characters are outside the player's scene but still part of
   * the world. 'skip' (default) keeps them out of the round's model budget —
   * a scene-scope decision, not a name rule: every same-room character is
   * judged regardless of naming. 'judge' asks the model from the actor's own
   * room and hides the protagonist's move/events from it (full simulation;
   * measured ~6s per call, so a 14-actor round does not fit the wait budget).
   * Either way the reason is logged. */
  offscreenPolicy?: 'skip' | 'judge';
  /** Experimental structured-action arm: attach category/targetIds/itemIds/
   * destination/conditions to an accepted act. Default off keeps the value
   * shape `{kind,text}` every caller and test already relies on. */
  structuredActions?: boolean;
  /** S43 open-parse port: model-produced ActionStructure. Validated against
   * world ids; the program structure stays the control arm. */
  actionParser?: import('../../micro/action-parse').ActionParser;
  /** Experimental protagonist autonomy: the player's input is an intent the
   * character may accept, adjust, hesitate or refuse. Default off keeps the
   * frozen-command control behavior. */
  protagonistAutonomy?: boolean;
  /** Experiment overrides: decide the autonomy arm as if the protagonist had
   * this personality text / sanity, without changing the world state. */
  protagonistPersonalityOverride?: string;
  protagonistSanityOverride?: number;
  /** S31c: force one situation flag so the same input can be replayed across
   * gear / injured ally / known danger / motive conditions. */
  protagonistConditions?: import('../../micro/protagonist').ProtagonistConditions;
  /** S48 experiment port: model decision for the autonomy arm. Validated
   * answers replace the regex arm; null/invalid falls back and is recorded. */
  protagonistDecisionModel?: import('../../micro/protagonist').ProtagonistDecisionModel;
  /** S32: hand the verdict to the narration snapshot (read-only material). */
  onProtagonistDecision?: (verdict: import('../../micro/protagonist').ProtagonistVerdict) => void;
  /** S47 experiment port: model-generated NPC action proposals, in model order.
   * When present, the program ranker is the recorded template control. */
  behaviorGenerator?: BehaviorGenerator;
  /** S50 experiment port: model order over the legal template candidates. */
  behaviorRanker?: BehaviorRanker;
  /** W1 experiment arm: NPC actions come from structured candidates ranked by
   * task relevance and recent-action novelty, instead of fixed templates. */
  actionSpace?: boolean;
  /** S30b exploration: probability of picking a non-top legal candidate so
   * unselected actions collect real outcomes. Experiment arm only. */
  exploreEpsilon?: number;
  exploreRandom?: () => number;
  actionHistory?: ActionSpaceHistory;
  /** Called with the chosen space action so the model can route delegations. */
  onActionChosen?: (entry: { actorId: Id; text: string; verb: string; targetId?: Id; locationId?: Id; delegated?: boolean }) => void;
  /** Target-addressed events (delegations) that must reach the actor even when
   * the actor is off-screen for the player's scene. */
  eventsFor?: (actorId: Id) => string[];
  /** Experimental NPC behavior arm: the head picks a routine category and the
   * template writes the text; null/other falls back to the LLM. */
  behavior?: (request: { input: string }) => Promise<string | null> | string | null;
  /** A task-goal copy from the LLM accepts a checked template candidate
   * instead of spending the repair calls. Default on; false keeps the repair
   * path for prompt experiments. */
  templateFallback?: boolean;
  /** Evaluation arm (S05): never call the LLM for an action. Use a checked
   * template candidate when one exists, otherwise skip with a recorded reason. */
  templateOnly?: boolean;
  /** Evaluation arm (S05): targets never fall back to the LLM. A rule/scorer
   * abstention becomes an empty target list with a recorded reason. */
  targetsNoLlm?: boolean;
  /** Micro-only arm (S06): reaction abstention uses a neutral template. */
  microOnly?: boolean;
  /** Three candidate judges (task/personality/scene); null falls back. */
  judge?: (pairs: Array<{ context: string; text: string }>) => Promise<Array<{ task: number; personality: number; scene: number }> | null> | Array<{ task: number; personality: number; scene: number }> | null;
  /** When the protagonist is the admitted reaction target, the player's own
   * character must not be written by a model. 'minimal' returns a program
   * line that asserts no decision (default); 'model' opts into generation. */
  protagonistReaction?: 'minimal' | 'model';
  /** Recent committed happenings (results / narration summaries). The caller
   * owns the log; this module never invents events. */
  recentEvents?: () => readonly string[];
  /** Extra names the model may use for an entity (nicknames, titles). */
  aliases?: Record<Id, string[]>;
  capturePrompts?: boolean;
  onCall?: (call: ActionCallEvidence) => void;
  now?: () => number;
  /** Micro targets port: rules plus a small scorer propose target ids from the
   * declared call input. Returning null means "abstain, ask the LLM"; a
   * rejected proposal is recorded and also falls back. */
  microTargets?: MicroTargetsFn;
  /** Reaction micro workflow: trigger class + intent candidates + the three
   * judges. Returning null falls back to the LLM reaction writer. */
  microReaction?: MicroReactionFn;
}

export interface MicroTargetsRequest {
  state: WorldState;
  sourceId: Id;
  actionText: string | null;
  maxTargets: number;
}

export interface MicroTargetsResult {
  targets: string[];
  /** rules = program match; model = the int8 pair scorer. */
  source?: 'rules' | 'model';
}

export type MicroTargetsFn = (request: MicroTargetsRequest) => Promise<MicroTargetsResult | null> | MicroTargetsResult | null;

export interface MicroReactionRequest {
  scene: ActionScene;
  source: SceneCharacter;
  sourceActionText: string;
  state: WorldState;
}

export type MicroReactionFn = (request: MicroReactionRequest) => Promise<string | null> | string | null;

export interface ActionHandlers {
  action(key: string, input: Json): Promise<HandlerResult>;
  targets(key: string, input: Json): Promise<HandlerResult>;
  reaction(key: string, input: Json): Promise<HandlerResult>;
}

/** Structural mirrors of the scheduler's declared call inputs. Kept local so
 * this module does not claim ownership of schedule.ts types. */
export interface ActionCallInput {
  actor?: Id;
  advance?: { inputText?: string | null; intentStatus?: string } | null;
  workingState?: unknown;
}

/** S47: one model-proposed NPC action. Ids must resolve to the scene; the
 * engine drops proposals with unknown ids and checks the text structurally. */
export interface BehaviorProposal {
  text: string;
  verb?: string;
  category?: import('./structure').ActionCategory;
  targetId?: Id;
  objectId?: Id;
  locationId?: Id;
  taskId?: Id;
  planStage?: import('../../micro/action-space').ActionPlanStage;
}

export type BehaviorGenerator = (input: {
  actorId: Id;
  actorName: string;
  personality: string[];
  sanity: number;
  tasks: Array<{ id: Id; goal: string; status: string }>;
  visible: Array<{ id: Id; name: string }>;
  items: Array<{ id: Id; name: string }>;
  held: Array<{ id: Id; name: string }>;
  recentEvents: string[];
  history: string[];
}) => Promise<BehaviorProposal[] | null> | BehaviorProposal[] | null;

/** S50: a model orders the legal template candidates the program enumerated.
 * Only ids from the provided set are accepted; missing ids keep their relative
 * template order. */
export interface BehaviorRankerInput {
  actorId: Id;
  actorName: string;
  personality: string[];
  sanity: number;
  tasks: Array<{ id: Id; goal: string; status: string }>;
  visible: Array<{ id: Id; name: string }>;
  items: Array<{ id: Id; name: string }>;
  held: Array<{ id: Id; name: string }>;
  recentEvents: string[];
  worldId: string;
  roomName: string;
  candidates: Array<{ id: string; text: string; category: string; taskGoal: string | null }>;
}

export type BehaviorRanker = (input: BehaviorRankerInput) =>
  Promise<{ order: string[] } | null> | { order: string[] } | null;

export interface TargetsCallInput {
  sourceId?: Id;
  actionText?: string | null;
  workingState?: unknown;
}

export interface ReactionCallInput {
  sourceId?: Id;
  sourceActionText?: string | null;
  memberId?: Id;
  rollId?: Id;
  workingState?: unknown;
}
