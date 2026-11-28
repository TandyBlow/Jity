/** N21 句组模型的浏览器实现：与 boundary-model 共用 murmurhash/特征，权重不同。
 *  只判定“两个相邻片段是否同属一个子句”，不参与产品默认渲染。 */
import asset from './grouping-model.json';
import { boundaryFeatures, murmurhash3_32, type BoundaryPair } from './boundary-model';

const HASH_DIM = 4096;
const WEIGHTS = asset.weights as number[];

export function groupingScore(pair: BoundaryPair, names: string[]): number {
  let total = asset.intercept;
  for (const feature of boundaryFeatures(pair, names)) {
    total += WEIGHTS[Math.abs(murmurhash3_32(feature)) % HASH_DIM];
  }
  return total;
}

/** true = 与上一个片段同属一个子句。 */
export function sameClause(pair: BoundaryPair, names: string[]): boolean {
  return groupingScore(pair, names) > 0;
}
