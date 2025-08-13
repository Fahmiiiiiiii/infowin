def get_color_emoji(number: int) -> str:
    """
    Returns a colored circle emoji based on the number.
    """
    if number in [1, 3, 7, 9]:
        return "🟢"
    elif number in [2, 4, 6, 8]:
        return "🔴"
    elif number == 0:
        return "🔴|🟣"
    elif number == 5:
        return "🟢|🟣"
    else:
        return "⚪"
