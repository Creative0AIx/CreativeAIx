// O que todas as peças dos mascotes usam: material, cor e a função que põe uma malha na cena.
import type { Mesh } from "./geometry";
import type { Mat4, Transform, Vec3 } from "./math";

export type Group = "head" | "prop" | "floor";

export interface Material {
  color: Vec3;                     // sRGB 0..1
  metal?: number;
  rough?: number;
  opacity?: number;                // < 1 desenha depois, com mistura
  kind?: "skin" | "lens" | "felt" | "shadow" | "map" | "hair" | "screen" | "acrylic" | "glass" | "knit" | "water";
  finish?: "holo" | "galaxy" | "vinyl" | "stripes" | "checker" | "tiedye";      // acabamento especial do corpo
  second?: Vec3;                   // cor que faz par com a principal nos acabamentos de vinil
  map?: TextureName;
  glow?: number;
}

export type TextureName = "code" | "surf" | "screen" | "draw";

export type Put = (name: string, mesh: Mesh, mat: Material, at?: Transform | Mat4, group?: Group) => void;

export const hex = (value: string): Vec3 => [1, 3, 5].map((i) => parseInt(value.slice(i, i + 2), 16) / 255) as unknown as Vec3;

export const solid = (color: string, rough = 0.45, metal = 0): Material => ({ color: hex(color), rough, metal });

/** O cursor da marca. */
export const CURSOR: [number, number][] = [[0, 0.02], [0, -0.15], [0.037, -0.116], [0.066, -0.178], [0.098, -0.162],
  [0.068, -0.102], [0.118, -0.098]];
