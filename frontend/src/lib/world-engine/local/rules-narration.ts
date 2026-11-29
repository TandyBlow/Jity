/** 零参数叙事候选：玩家行动开场 + 只写增量事实 + 全部结算结果 + 时间收尾。
 *  输入是页面已经算好的事实句数组与结算原文，不调用任何模型。 */
import { projectFact } from './fact-projection';

const OUTCOME_PHRASE: Record<string, string> = {
  没有成功: '，却没有成功',
  只完成一部分: '，只完成了一部分',
  无法完成: '，没能完成',
  部分成功: '，只完成了一部分',
  失败: '，失败了',
};
const TIME = /^时间到了/u;
const SETTLE = '这一回合的结算结果';
const ACTION = /^玩家这回合让(.{1,4}?)做的事[：:](.+)$/u;

export interface RulesNarrationInput {
  /** instructNarrationInput 的 sentences：含行动行、时间行、世界事实与结算段。 */
  sentences: string[];
  resultsText: string;
  /** 本回合已经写过的状态句；只增不减，结果句不参与。 */
  skipFacts?: Set<string>;
  /** 本回合已经写过的结算结果（跨 point 去重同一句话）。 */
  skipResults?: Set<string>;
  /** 主角所在地能看见的角色名；给出时，场外角色的结算不写进正文。 */
  visibleNames?: string[];
  names: string[];
  protagonist: string;
}

function resultLine(raw: string): string | null {
  const line = raw.trim().replace(/^[；;]/u, '');
  if (!line || /^(?:去向|涉及|环境)=/u.test(line)) return null;
  const match = /^([^：:]{1,8})[：:](.+)$/u.exec(line);
  if (!match) return /^信息[=＝]/u.test(line) ? null : line.replace(/[。；]$/u, '');
  const actor = match[1].trim();
  const body = match[2].trim();
  const outcome = Object.keys(OUTCOME_PHRASE).find((key) => body.includes(key)) ?? '';
  // 结算把一条行动拆成多条时，括号标记之间没有标点；换成逗号再接。
  const action = body.replace(/[（(][^）)]*[）)]/gu, '，')
    .replace(/[，,]{2,}/gu, '，').replace(/^[，,]+|[。；，]+$/gu, '').trim();
  if (!action) return null;
  return `${actor}${action}${outcome ? OUTCOME_PHRASE[outcome] : ''}`;
}

/** 开场句直接取已经过滤过地点与“我”的玩家行动行。 */
function openingOf(sentences: string[]): string | null {
  const line = sentences.find((part) => part.startsWith('玩家这回合'));
  if (!line) return null;
  const match = ACTION.exec(line);
  if (!match) return null;
  const name = match[1];
  const body = match[2].trim().replace(/[，,、；;。\s]+$/u, '');
  if (!body) return null;
  // 把句中的“我”改成主角名；引语里的“我”保持原样
  const third = body.split(/(‘[^’]*’|“[^”]*”|「[^」]*」)/u)
    .map((part, index) => (index % 2 === 1 ? part : part.replace(/我/gu, name)))
    .join('');
  return third.startsWith(name) ? third : `${name}${third}`;
}

function grams(text: string): Set<string> {
  const chars = text.replace(/[^一-鿿]/gu, '');
  const out = new Set<string>();
  for (let i = 0; i + 1 < chars.length; i += 1) out.add(chars.slice(i, i + 2));
  return out;
}

/** 结算行已经写了同一动作时，开场不再复述。 */
function covers(result: string, opening: string): boolean {
  const source = grams(opening);
  if (!source.size) return false;
  const target = grams(result);
  let shared = 0;
  for (const gram of source) if (target.has(gram)) shared += 1;
  return shared / source.size >= 0.5;
}

function head(text: string, names: string[]): string | undefined {
  return names.find((name) => text.startsWith(name));
}

/** 相邻句同主语时并入一句，避免“路明非……。路明非……”。 */
function mergeSameHead(parts: string[], names: string[]): string[] {
  const out: string[] = [];
  for (const part of parts) {
    const last = out[out.length - 1];
    const name = head(part, names);
    if (last && name && head(last, names) === name && !part.slice(name.length).startsWith('的')) {
      out[out.length - 1] = `${last}，${part.slice(name.length)}`;
    } else {
      out.push(part);
    }
  }
  return out;
}

export function rulesNarration(input: RulesNarrationInput): string {
  // 状态句按片段身份去重；结算结果只在同一回合里去掉逐字相同的重复行。
  const skip = input.skipFacts ?? new Set<string>();
  const facts = input.sentences
    .filter((part) => !part.startsWith('玩家这回合') && !TIME.test(part) && !part.startsWith(SETTLE))
    .filter((part) => !skip.has(part));
  for (const part of facts) skip.add(part);
  const seenResults = input.skipResults ?? new Set<string>();
  const results = input.resultsText.split(/[；]/u).map(resultLine)
    .filter((line): line is string => Boolean(line))
    // 视角：场外角色的行动不写进正文（主角看不见，也读不成场景）
    .filter((line) => {
      if (!input.visibleNames) return true;
      const actor = input.names.find((name) => line.startsWith(name));
      return !actor || input.visibleNames.includes(actor);
    })
    .filter((line) => {
      if (seenResults.has(line)) return false;
      seenResults.add(line);
      return true;
    });
  const written = facts.map((part) => projectFact(part, input.names) ?? part);
  const declared = openingOf(input.sentences);
  const opening = declared && results.some((line) => covers(line, declared)) ? null : declared;
  const body: string[] = [];
  if (opening) body.push(opening);
  body.push(...results, ...written);
  const merged = mergeSameHead(body.map((part) => part.replace(/。$/u, '')), input.names);
  const paragraphs: string[] = [];
  if (merged.length) paragraphs.push(`${merged.join('。')}。`);
  // 本 point 没有可见的新内容时，用时间行兜底，避免空正文被判失败
  if (!paragraphs.length) {
    const time = input.sentences.find((part) => TIME.test(part));
    paragraphs.push(time ?? `${input.protagonist}这边暂时没有新的动静。`);
  }
  return paragraphs.join('\n\n');
}
