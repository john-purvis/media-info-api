# media_info_api/media/routes/catalog.py

from flask import (
    Blueprint,
    g,
    jsonify,
    request,
    url_for,
)

from media_info_api.common.middleware import (
    token_required,
)
from media_info_api.media.services.catalog import (
    s_catalog_create,
    s_catalog_delete,
    s_catalog_get,
    s_catalog_list,
    s_catalog_update,
)

catalog_bp = Blueprint("catalog", __name__)

# catalog routes (register with "catalog" prefix) ==================================

@catalog_bp.route("", methods=["POST"])
@token_required
def catalog_create():
    """
    create a new catalog in the database
    ---
    tags:
      - Catalog
    security:
      - AuthKey: []  # <--- Tells Swagger to fetch the token from the lock box
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            media_id:
                type: integer
            date_archived:
                type: string
                format: date-time
            location:
                type: string
            label:
                type: string
            file_media:
                type: string
            file_media_nfo:
                type: string
            file_media_img:
                type: string
            path_media_rel:
                type: string
            path_media_sub:
                type: string
            path_media_img:
                type: string
    responses:
      201:
        description: catalog created successfully
      400:
        description: bad request
      409:
        description: label already taken
    """
    # get custom claims from "g"
    current_user_id_str = g.current_user["sub"]  # noqa: F841
    current_username = g.current_user["username"]  # noqa: F841
    current_user_is_admin = g.current_user["is_admin"]  # noqa: F841

    data = request.get_json(silent=True) or {}

    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    if "media_id" in data:  # noqa: SIM102
        if data["media_id"] == None or data["media_id"].strip() == "":
            return jsonify({"error": "media_id is required"}), 400
    if "location" in data:  # noqa: SIM102
        if data["location"] == None or data["location"].strip() == "":
            return jsonify({"error": "location is required"}), 400
    if "label" in data:  # noqa: SIM102
        if data["label"] == None or data["label"].strip() == "":
            return jsonify({"error": "label is required"}), 400

    # replace any user_id with the current user id
    # data["user_id"] = int(current_user_id_str)

    success, data = s_catalog_create(data)
    if not success:
        if "required" in data:
            return jsonify({"error": f"{data}"}), 400
        if "already exists" in data:
            return jsonify({"error": f"{data}"}), 409
        if "database is locked" in data:
            return jsonify(
                {"error": "the database is locked - contact the administrator"}
            ), 500

        return jsonify(
            {"error": "an error has occurred - contact the administrator"}
        ), 500

    return jsonify(data), 201

@catalog_bp.route("/<int:catalog_id>", methods=["GET"])
@token_required
def r_get_catalog(catalog_id):
    """
    get catalog by id
    ---
    tags:
      - Catalog
    security:
      - AuthKey: []  # <--- Tells Swagger to fetch the token from the lock box
    parameters:
      - name: catalog_id
        in: path
        type: integer
        required: true
    responses:
      401:
        description: unauthorized (not logged in)
      403:
        description: access denied (not an admin)
      200:
        description: successfully returned catalog
        content:
          application/json:
            schema:
            type: object
            properties:
                id:
                    type: integer
                media_id:
                    type: integer
                date_created:
                    type: datetime
                date_archived:
                    type: datetime
                location:
                    type: string
                label:
                    type: string
                file_media:
                    type: string
                file_media_nfo:
                    type: string
                file_media_img:
                    type: string
                path_media_rel:
                    type: string
                path_media_sub:
                    type: string
                path_media_img:
                    type: string
    """
    # get custom claims from "g"
    current_user_id_str = g.current_user["sub"]
    current_username = g.current_user["username"]  # noqa: F841
    current_user_is_admin = g.current_user["is_admin"]

    success, data = s_catalog_get(current_user_id_str, current_user_is_admin, catalog_id)
    if not success:
        return jsonify({"error": f"{data}"}), 404

    return jsonify(data), 200

@catalog_bp.route("", methods=["GET"])
@token_required
def r_catalog_list():
    """
    list all catalog(s)
    ---
    tags:
      - Catalog
    security:
      - AuthKey: []  # <--- Tells Swagger to fetch the token from the lock box
    parameters:
      - name: page
        in: query
        type: integer
        required: false
        default: 1
        description: The page number to retrieve
      - name: per_page
        in: query
        type: integer
        required: false
        default: 10
        description: Number of items per page
    responses:
      401:
        description: unauthorized (not logged in)
      403:
        description: access denied (not an admin)
      200:
        description: successfully returned a list of media
        content:
          application/json:
            schema:
            type: array
            items:
                type: object
                properties:
                    id:
                        type: integer
                    media_id:
                        type: integer
                    date_created:
                        type: datetime
                    date_archived:
                        type: datetime
                    location:
                        type: string
                    label:
                        type: string
                    file_media:
                        type: string
                    file_media_nfo:
                        type: string
                    file_media_img:
                        type: string
                    path_media_rel:
                        type: string
                    path_media_sub:
                        type: string
                    path_media_img:
                        type: string
    """
    MAX_PER_PAGE = 400

    # get custom claims from "g"
    current_user_id_str = g.current_user["sub"]
    current_username = g.current_user["username"]  # noqa: F841
    current_user_is_admin = g.current_user["is_admin"]

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    if not isinstance(page, int) or page == None or page < 1:
        return jsonify({"error": f"page must be a number between 1 and {MAX_PER_PAGE}"}), 400
    if not isinstance(page, int) or (per_page < 1 or per_page > MAX_PER_PAGE):
        return jsonify(
            {"error": f"per_page must be a number between 1 and {MAX_PER_PAGE}"}
        ), 400

    success, data = s_catalog_list(
        current_user_id_str, current_user_is_admin, page, per_page
    )

    if success:
        # Attach ready-to-use forward/backward URLs
        data["prev_url"] = (
            url_for(request.endpoint, page=data["prev_num"], per_page=per_page)
            if data["has_prev"]
            else None
        )
        data["next_url"] = (
            url_for(request.endpoint, page=data["next_num"], per_page=per_page)
            if data["has_next"]
            else None
        )

    return jsonify(data), 200

@catalog_bp.route("/<int:catalog_id>", methods=["PATCH"])
@token_required
def r_catalog_update(catalog_id):
    """
    Update the details for a catalog in the database.
    ---
    tags:
      - Catalog
    security:
      - AuthKey: []  # <--- Tells Swagger to fetch the token from the lock box
    parameters:
      - name: catalog_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            media_id:
                type: integer
            date_created:
                type: string
                format: date-time
            date_archived:
                type: string
                format: date-time
            location:
                type: string
            label:
                type: string
            file_media:
                type: string
            file_media_nfo:
                type: string
            file_media_img:
                type: string
            path_media_rel:
                type: string
            path_media_sub:
                type: string
            path_media_img:
                type: string
    responses:
      200:
        description: Catalog updated successfully
        content:
          application/json:
            schema:
            type: object
            properties:
                id:
                    type: integer
                media_id:
                    type: integer
                date_created:
                    type: string
                    format: date-time
                date_archived:
                    type: string
                    format: date-time
                location:
                    type: string
                label:
                    type: string
                file_media:
                    type: string
                file_media_nfo:
                    type: string
                file_media_img:
                    type: string
                path_media_rel:
                    type: string
                path_media_sub:
                    type: string
                path_media_img:
                    type: string
      400:
        description: Invalid request body
      401:
        description: Unauthorized (not logged in)
      404:
        description: Catalog not found
      409:
        description: Catalog with that title already exists
    """
    # Filter by owner handles ownership check to maintain consistency and
    # not leak information.  An attacker receiving 404 for GET, but 403 on
    # UPDATE and DELETE would deduce that the ID existed. No 403 required here.

    # get custom claims from "g"
    current_user_id_str = g.current_user["sub"]
    current_username = g.current_user["username"]  # noqa: F841
    current_user_is_admin = g.current_user["is_admin"]

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    if "media_id" in data:  # noqa: SIM102
        if data["media_id"] == None or data["media_id"].strip() == "":
            return jsonify({"error": "media_id is required"}), 400
    if "location" in data:  # noqa: SIM102
        if data["location"] == None or data["location"].strip() == "":
            return jsonify({"error": "location is required"}), 400
    if "label" in data:  # noqa: SIM102
        if data["label"] == None or data["label"].strip() == "":
            return jsonify({"error": "label is required"}), 400

    success, data = s_catalog_update(
        current_user_id_str, current_user_is_admin, catalog_id, data
    )

    if not success:
        if "nothing to update" in data:
            return jsonify({"error": "nothing to update"}), 400
        if "required" in data:
            return jsonify({"error": f"{data}"}), 400
        if "not found" in data:
            return jsonify({"error": f"{data}"}), 404
        if "already exists" in data:
            return jsonify({"error": f"{data}"}), 409
        if "database is locked" in data:
            return jsonify(
                {"error": "the database is locked - contact the administrator"}
            ), 500

        return jsonify(
            {"error": "an error has occurred - contact the administrator"}
        ), 500

    return jsonify(data), 200

@catalog_bp.route("/<int:catalog_id>", methods=["DELETE"])
@token_required
def r_catalog_delete(catalog_id):
    """
    Delete a catalog from the database.
    ---
    tags:
      - Catalog
    security:
      - AuthKey: []  # <--- Tells Swagger to fetch the token from the lock box
    parameters:
      - name: catalog_id
        in: path
        type: integer
        required: true
    responses:
      204:
        description: Catalog deleted successfully
      401:
        description: Unauthorized (not logged in)
      404:
        description: Catalog not found
    """
    # Filter by owner handles ownership check to maintain consistency and
    # not leak information.  An attacker receiving 404 for GET, but 403 on
    # UPDATE and DELETE would deduce that the ID existed. No 403 required here.

    # get custom claims from "g"
    current_user_id_str = g.current_user["sub"]
    current_username = g.current_user["username"]  # noqa: F841
    current_user_is_admin = g.current_user["is_admin"]

    success, data = s_catalog_delete(current_user_id_str, current_user_is_admin, catalog_id)

    if not success:
        if "catalog not found" in data:
            return jsonify({"error": "catalog not found"}), 404
        if "database is locked" in data:
            return jsonify(
                {"error": "the database is locked - contact the administrator"}
            ), 500

        return jsonify(
            {"error": "an error has occurred - contact the administrator"}
        ), 500

    return "", 204

# endregion
