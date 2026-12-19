
import numpy as np

from scipy import ndimage


NAME = "Анализ фрагментации лесного покрова"

MIN_AREA_HA = 0.1


def forest_components(array, forest_id, pixel_km2):

    # Выделяю пиксели класса лесов.

    forest_mask = array == forest_id

    # Объединяю соседние лесные пиксели
    # по общей стороне.

    structure = ndimage.generate_binary_structure(
        2,
        1
    )

    components, count = ndimage.label(

        forest_mask,

        structure=structure

    )

    # Определяю количество пикселей
    # в каждом лесном массиве.

    pixel_counts = np.bincount(

        components.ravel()

    )[1:]

    # Перевожу площади массивов в гектары.

    pixel_ha = pixel_km2 * 100

    areas = pixel_counts * pixel_ha

    return components, areas


def extension(maps, card, result):

    # Проверяю наличие класса лесов.

    classes = card["classes"]

    forest_id = next(

        (

            i for i, name in enumerate(classes)

            if name.casefold() in
            ["леса", "лес", "деревья"]

        ),

        None

    )

    if forest_id is None:

        return {

            "name": NAME,

            "table": None,

            "text": "В классификации отсутствует класс лесов"

        }

    pixel_km2 = float(
        result["pixel_km2"]
    )

    if pixel_km2 <= 0:

        raise ValueError(
            "Некорректная площадь пикселя"
        )

    table = []

    descriptions = []

    # Задаю категории лесных массивов
    # в зависимости от их площади.

    categories = [

        ("Очень мелкие: 0,1–1 га", 0.1, 1),

        ("Мелкие: 1–10 га", 1, 10),

        ("Средние: 10–100 га", 10, 100),

        ("Крупные: 100–1000 га", 100, 1000),

        ("Очень крупные: от 1000 га", 1000, np.inf)

    ]

    for period in sorted(maps, key=str):

        array = np.asarray(
            maps[period]
        )

        components, raw_areas = forest_components(

            array,

            forest_id,

            pixel_km2

        )

        # Исключаю массивы меньше установленного порога.

        areas = raw_areas[
            raw_areas >= MIN_AREA_HA
        ]

        total_area = float(
            areas.sum()
        )

        forest_area = float(
            raw_areas.sum()
        )

        excluded_area = (
            forest_area - total_area
        )

        # Рассчитываю характеристики каждой категории.

        for category, lower, upper in categories:

            selected = areas[

                (areas >= lower) &

                (areas < upper)

            ]

            area_sum = float(
                selected.sum()
            )

            table.append({

                "Период": str(period),

                "Категория": category,

                "Количество массивов": int(
                    len(selected)
                ),

                "Площадь, га": round(
                    area_sum, 2
                ),

                "Средняя площадь, га":

                    round(
                        float(selected.mean()), 2
                    )

                    if len(selected) else None,

                "Минимальная площадь, га":

                    round(
                        float(selected.min()), 2
                    )

                    if len(selected) else None,

                "Максимальная площадь, га":

                    round(
                        float(selected.max()), 2
                    )

                    if len(selected) else None,

                "Доля площади массивов, %":

                    round(
                        100 * area_sum / total_area,
                        2
                    )

                    if total_area > 0 else 0.0

            })

        # Добавляю итоговые характеристики.

        table.append({

            "Период": str(period),

            "Категория": "Итого",

            "Количество массивов": int(
                len(areas)
            ),

            "Площадь, га": round(
                total_area, 2
            ),

            "Средняя площадь, га":

                round(
                    float(areas.mean()), 2
                )

                if len(areas) else None,

            "Минимальная площадь, га":

                round(
                    float(areas.min()), 2
                )

                if len(areas) else None,

            "Максимальная площадь, га":

                round(
                    float(areas.max()), 2
                )

                if len(areas) else None,

            "Доля площади массивов, %":

                100.0 if total_area > 0 else 0.0

        })

        # Вычисляю долю мелких лесных фрагментов.

        small_area = float(

            areas[
                areas < 10
            ].sum()

        )

        small_share = (

            100 * small_area / total_area

            if total_area > 0 else 0

        )

        descriptions.append(

            f"{period}: выявлено {len(areas)} лесных "
            f"массивов площадью от {MIN_AREA_HA} га. "
            f"Общая площадь лесного покрова — "
            f"{forest_area:.2f} га. "
            f"Площадь учтенных массивов — "
            f"{total_area:.2f} га. "
            f"Доля массивов площадью менее 10 га — "
            f"{small_share:.2f}% от площади учтенных "
            f"массивов. Исключено мелких пятен "
            f"площадью {excluded_area:.2f} га."

        )

    return {

        "name": NAME,

        "table": table,

        "text": " ".join(descriptions)

    }
