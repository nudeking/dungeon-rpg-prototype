"""Pure game logic. Nothing in this package may import pygame or any UI library.

Keeping the core UI-free is what makes it portable: the same logic can later
run under a web front end (pygbag/WebAssembly) or be ported to another
language without rewriting the rules.
"""
