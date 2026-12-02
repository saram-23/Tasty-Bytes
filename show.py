import sqlite3
from nutrition import get_recipe_nutrition
from db import get_connection, map_ingredients, normalize
from fastapi import FastAPI, Form, Request, status, HTTPException, APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/recipes/{recipe_id}", response_class=HTMLResponse)
async def view_recipe_details(request: Request, recipe_id: int):
	conn = get_connection()
	recipe = {}
	ing_info = []
	try:
		with conn:
			#get recipe details
			cursor = conn.execute("""
				SELECT * FROM recipes
				WHERE recipe_id = ?
				""",
				(recipe_id,),
			)
			row = cursor.fetchone()
			if row is None:
				raise HTTPException(status_code=404, detail="Recipe not found")
			recipe = dict(row)

			#get related ingredient_ids
			cursor = conn.execute("""
				SELECT * FROM recipe_ingredients
				WHERE recipe_id = ?
				ORDER BY sort_order
				""",
				(recipe_id,),
			)
			for i in cursor.fetchall():
				ing_info.append(dict(i))
	finally:
		conn.close()

	#preparing information
	results = {
		"recipe": {
			"title": recipe["title"],
			"cooking_h": recipe["cooking_h"],
			"cooking_min": recipe["cooking_min"],
			"servings": recipe["servings"],
			"instructions": recipe["instructions"],
		},
	}

	#ingredient information
	ingredient_key = map_ingredients()
	ingredients = []

	for i in ing_info:
		for key, value in ingredient_key.items():
			if value == i["ingredient_id"]:
				ing = {
					"name": key,
					"quantity": i["quantity"],
					"unit": i["unit"]
				}

				ingredients.append(ing)
				break

	results.update({"ingredients": ingredients})

	#nutrition
	conn = get_connection()
	results.update({"nutrition": get_recipe_nutrition(recipe_id, conn)})

	return templates.TemplateResponse(
		request=request,
		name="recipe_detail.html",
		context=results,
	)
