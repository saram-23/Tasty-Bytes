import sqlite3
from db import get_connection, map_recipes, normalize, map_ingredients
from fastapi import FastAPI, Form, Request, status, APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="templates")

#won't be updated if any more ingredients will be added in the database
#but so far this shouldn't be possible
ingredients = [
	{"ingredient_id": ing_id, "name": name}
	for name, ing_id in map_ingredients().items()
]

@router.get("/recipes/new", response_class=HTMLResponse)
async def get_new_recipe_form(request: Request):
	return templates.TemplateResponse(
		request=request,
		name="recipe_new.html",
		context={"ingredients": ingredients},
	)

def pass_error(request: Request, error: str, submitted_form: dict, filename: str = "recipe_new.html"):
	return templates.TemplateResponse(
		request=request,
		name=filename,
		context={"form":submitted_form, "ingredients": ingredients,
			"error": error},
		status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)

@router.post("/recipes/new")
async def create_recipe(
	request: Request,
	title: str = Form(default=''),
	cooking_h: int | None = Form(default=None),
	cooking_min: int | None = Form(default=None),
	servings: int | None = Form(default=None),
	ingredient_ids: list[int] = Form(default_factory=list),
	quantities: list[float] = Form(default_factory=list),
	units: list[str] = Form(default_factory=list),
	instructions: str = Form(default=''),
	):

	#preparing data
	quantities = quantities or []
	units = units or []

	ingredient_rows = []
	ing_count = 0;
	for ing_id, qty, u in zip(ingredient_ids, quantities, units):
		if u == None:
			u_clean = " "
		else:
			u_clean = normalize(u)
		#ignore incomplete ingredients
		if (ing_id is not None) and (qty is not None) and u_clean != " ":
			ing_count += 1
			ingredient_rows.append((ing_id, qty, u, ing_count))

	submitted_form = {
		"title": title,
		"cooking_h": cooking_h,
		"cooking_min": cooking_min,
		"servings": servings,
		"instructions": instructions,
		"ingredients": [
			{"ingredient_id": ing_id, "quantity": qty, "unit": u, "sort_order": idx}
			for ing_id, qty, u, idx in ingredient_rows
		],
	}

	#checking title
	recipe_key = map_recipes()
	t = normalize(title)
	for key in recipe_key.keys():
		if t == normalize(key):
			return pass_error(request,
				"This recipe title is already in use.",
				submitted_form)
	if t == " ":
		return pass_error(request,
			"Please introduce a recipe title.",
			submitted_form)

	#checking cooking time
	if (cooking_h is None or cooking_min is None or
		isinstance(cooking_h, bool) or
		isinstance(cooking_min, bool) or
		cooking_h + cooking_min <= 0 or
		cooking_h < 0 or cooking_min < 0):
		return pass_error(request,
			"Invalid cooking time.",
			submitted_form)

	#checking servings
	if isinstance(servings, bool) or servings is None or servings < 1:
		return pass_error(request,
			"Invalid servings count.",
			submitted_form)

	#checking instructions
	if instructions is None or normalize(instructions) == " ":
		return pass_error(request,
			"Don't forget to add the instructions!",
			submitted_form)

	#checking ingredients
	accepted_units = ["g", "gram", "grams", "kg", "mg", "ml", "l"]

	if ingredient_rows == []:
		return pass_error(request,
			"Don't forget to add the ingredients!",
			submitted_form)

	valid_ids = map_ingredients().values()
	ing_in_recipe = set()
	for ing_id, qty, u, idx in ingredient_rows:
		if ing_id not in valid_ids:
			return pass_error(request,
				"Invalid ingredient.",
				submitted_form)

		if ing_id in ing_in_recipe:
			return pass_error(request,
				"Repeating ingredient!",
				submitted_form)
		else:
			ing_in_recipe.add(ing_id)

		if isinstance(qty, bool) or qty <= 0:
			return pass_error(request,
				"Invalid quantity.",
				submitted_form)

		#checking unit
		if normalize(u) not in accepted_units:
			return pass_error(request,
				"Please use one of the following units: g, gram, grams, kg, mg, ml or l!",
				submitted_form)

	#insert new recipe into the database
	conn = get_connection()
	try:
		with conn:
			cursor = conn.execute("""
				INSERT INTO recipes (title, cooking_h, cooking_min, servings, instructions)
				VALUES (?, ?, ?, ?, ?)
				""",
				(title, cooking_h, cooking_min, servings, instructions)
			)

			r_id = cursor.lastrowid
			for ing_id, qty, u, idx in ingredient_rows:
				conn.execute("""
					INSERT INTO recipe_ingredients (recipe_id,
						ingredient_id, quantity, unit, sort_order)
					VALUES (?, ?, ?, ?, ?)
					""",
					(r_id, ing_id, qty, u, idx)
				)

	finally:
		conn.close()

	return RedirectResponse(url=f"/recipes/{r_id}", status_code=status.HTTP_303_SEE_OTHER)
