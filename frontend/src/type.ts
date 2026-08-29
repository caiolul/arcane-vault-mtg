export type Details = {image_url?:string;mana_cost?:string;type_line?:string;oracle_text?:string;colors?:string[];found?:boolean};
export type Card = {id:number;folder:string;name:string;quantity:number;details?:Details};
export type DeckCard = {id:number;name:string;quantity:number;commander:boolean};
export type Deck = {id:number;name:string;format:"commander"|"sixty";cards:DeckCard[]};
