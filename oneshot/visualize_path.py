import argparse
import os
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image
import tqdm


ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
SMALL_MAP_FOLDER = os.path.join(ROOT_DIR, "maps", "small", "maps")
LARGE_MAP_FOLDER = os.path.join(ROOT_DIR, "maps", "large", "maps")


def create_gif(image_folder, output_path, duration=100, end_frame_duration=2000):
    image_paths = [
        os.path.join(image_folder, name)
        for name in sorted(os.listdir(image_folder))
        if name.endswith(".png")
    ]
    images = [Image.open(path) for path in image_paths]

    if not images:
        print("No images found in the folder")
        return

    durations = [duration] * (len(images) - 1) + [end_frame_duration]
    images[0].save(
        output_path,
        save_all=True,
        append_images=images[1:],
        duration=durations,
        loop=0,
    )

    for image in images:
        image.close()


def parse_map_file(map_file):
    with open(map_file, "r") as f:
        lines = f.readlines()

    map_lines = []
    reading_map = False
    for line in lines:
        line = line.strip()
        if line.startswith("map"):
            reading_map = True
            continue
        if reading_map and line:
            map_lines.append(line)

    if not map_lines:
        raise ValueError(f"No map data found in {map_file}")

    height = len(map_lines)
    width = len(map_lines[0])
    grid_map = np.zeros((height, width), dtype=int)

    for row, line in enumerate(map_lines):
        for col, char in enumerate(line):
            if char in ["@", "O", "T", "W"]:
                grid_map[row, col] = 1

    return grid_map


def parse_scene(scen_file):
    start_locations = []
    goal_locations = []
    agent_sizes = []

    with open(scen_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("version"):
                continue

            tokens = line.split("\t")
            if len(tokens) < 9:
                tokens = line.split()

            if len(tokens) < 9:
                continue

            start_col = int(tokens[4])
            start_row = int(tokens[5])
            goal_col = int(tokens[6])
            goal_row = int(tokens[7])

            start_locations.append((start_row, start_col))
            goal_locations.append((goal_row, goal_col))

            size = 1
            if len(tokens) >= 10:
                try:
                    size = int(tokens[9])
                except ValueError:
                    size = 1
            agent_sizes.append(size)

    return (
        np.array(start_locations, dtype=int),
        np.array(goal_locations, dtype=int),
        agent_sizes,
    )


def resolve_map_file(args):
    if args.mapFile:
        if not os.path.exists(args.mapFile):
            raise FileNotFoundError(f"Map file not found: {args.mapFile}")
        return args.mapFile

    if not args.mapName:
        raise ValueError("Provide either --mapFile or --mapName")

    if args.mapFolder:
        candidates = [os.path.join(args.mapFolder, f"{args.mapName}.map")]
    elif args.agentMode == "large" or args.largeAgents:
        candidates = [os.path.join(LARGE_MAP_FOLDER, f"{args.mapName}.map")]
    elif args.agentMode == "small":
        candidates = [os.path.join(SMALL_MAP_FOLDER, f"{args.mapName}.map")]
    else:
        candidates = [
            os.path.join(SMALL_MAP_FOLDER, f"{args.mapName}.map"),
            os.path.join(LARGE_MAP_FOLDER, f"{args.mapName}.map"),
        ]

    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    searched = ", ".join(candidates)
    raise FileNotFoundError(f"Map file not found. Searched: {searched}")


def infer_large_mode(args, map_file, agent_sizes):
    if args.largeAgents or args.agentMode == "large":
        return True
    if args.agentMode == "small":
        return False
    if any(size > 1 for size in agent_sizes):
        return True
    return os.path.abspath(map_file).startswith(os.path.abspath(LARGE_MAP_FOLDER))


def draw_goals(ax, goals, agent_sizes, colors, large_mode, num_agents):
    for i in range(min(num_agents, len(goals))):
        goal_row, goal_col = goals[i]
        size = agent_sizes[i]

        if large_mode:
            center_x = goal_col + (size - 1) / 2.0
            center_y = goal_row + (size - 1) / 2.0
            marker_size = max(60, 50 * size)
            alpha = 0.55
            linewidth = 2
        else:
            center_x = goal_col
            center_y = goal_row
            marker_size = 120
            alpha = 1.0
            linewidth = 3

        ax.scatter(
            center_x,
            center_y,
            s=marker_size,
            c=[colors[i % len(colors)]],
            marker="x",
            linewidths=linewidth,
            alpha=alpha,
            zorder=3,
        )


def draw_agent(ax, position, color, alpha, size, large_mode):
    row, col = position
    if large_mode:
        rect = Rectangle(
            (col - 0.5, row - 0.5),
            size,
            size,
            linewidth=1,
            edgecolor="black",
            facecolor=color,
            alpha=alpha,
            zorder=2,
        )
        ax.add_patch(rect)
        return

    ax.scatter(
        col,
        row,
        s=150,
        c=[color],
        alpha=alpha,
        edgecolors="black",
        linewidth=1,
        marker="s",
        zorder=2,
    )


def create_animation(args):
    map_file = resolve_map_file(args)
    map_name = args.mapName or os.path.splitext(os.path.basename(map_file))[0]
    mapdata = parse_map_file(map_file)
    height, width = mapdata.shape

    paths = np.load(args.pathsNpyFilePath)
    if paths.ndim != 3 or paths.shape[2] != 2:
        raise ValueError("Expected paths .npy shape (T, N, 2)")

    max_plan_length = paths.shape[0]
    num_agents = paths.shape[1]
    goals = None
    agent_sizes = [1] * num_agents
    status_text = ""
    text_color = "black"

    if args.scenFile:
        if not os.path.exists(args.scenFile):
            raise FileNotFoundError(f"Scenario file not found: {args.scenFile}")

        _, goals, scen_sizes = parse_scene(args.scenFile)
        if len(scen_sizes) >= num_agents:
            agent_sizes = scen_sizes[:num_agents]

        if len(goals) >= num_agents and max_plan_length > 0:
            success = np.all(paths[-1] == goals[:num_agents])
            status_text = "Success" if success else "In Progress / Fail"
            text_color = "green" if success else "red"

    large_mode = infer_large_mode(args, map_file, agent_sizes)

    if max_plan_length > 0:
        last_row = paths[-1]
        repeated_rows = np.tile(last_row, (args.endHoldFrames, 1, 1))
        paths = np.vstack([paths, repeated_rows])
    total_frames = paths.shape[0]

    tmp_folder = args.tmpFolderToSaveImages
    if os.path.exists(tmp_folder):
        shutil.rmtree(tmp_folder)
    os.makedirs(tmp_folder, exist_ok=True)

    cmap = plt.get_cmap("tab20")
    colors = [cmap(i % 20) for i in range(max(num_agents, 1))]

    print(f"Rendering {total_frames} frames for {num_agents} agents")
    print(f"Map: {map_file}")
    print(f"Mode: {'large' if large_mode else 'small'}")

    for frame in tqdm.tqdm(range(total_frames), desc="Creating visualization"):
        fig, ax = plt.subplots(figsize=(10, 10))
        ax.imshow(
            mapdata,
            cmap="Greys",
            alpha=0.8,
            extent=[-0.5, width - 0.5, height - 0.5, -0.5],
        )
        ax.set_axis_off()

        if goals is not None:
            draw_goals(ax, goals, agent_sizes, colors, large_mode, num_agents)

        path_index = min(frame, max_plan_length - 1)
        for agent_id in range(num_agents):
            position = paths[frame, agent_id]
            alpha = 1.0
            if goals is not None and agent_id < len(goals):
                alpha = 0.55 if np.array_equal(position, goals[agent_id]) else 1.0
            draw_agent(
                ax,
                position,
                colors[agent_id % len(colors)],
                alpha,
                agent_sizes[agent_id],
                large_mode,
            )

        title = f"{map_name}: t = {max(path_index, 0)}"
        if status_text:
            title += f" ({status_text})"
        ax.set_title(title, color=text_color, fontsize=14, fontweight="bold")

        info_text = f"Agents: {num_agents}"
        if goals is not None and max_plan_length > 0:
            at_goal = sum(
                1
                for i in range(min(num_agents, len(goals)))
                if np.array_equal(paths[path_index, i], goals[i])
            )
            info_text += f" | At Goal: {at_goal}/{num_agents}"
        ax.text(
            0.02,
            0.98,
            info_text,
            transform=ax.transAxes,
            fontsize=10,
            va="top",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
        )

        filename = os.path.join(tmp_folder, f"{frame:05d}.png")
        plt.tight_layout()
        plt.savefig(filename, dpi=100, bbox_inches="tight", pad_inches=0.1)
        plt.close(fig)

    create_gif(tmp_folder, args.outputGif)
    shutil.rmtree(tmp_folder)
    print(f"Animation saved to: {args.outputGif}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Visualize small or large-agent paths from a saved .npy file"
    )
    parser.add_argument(
        "pathsNpyFilePath",
        type=str,
        help="Path to the .npy file containing paths, e.g. EPIBT/paths.npy",
    )
    parser.add_argument(
        "--mapFile",
        type=str,
        default="",
        help="Path to a .map file. Overrides --mapName/--mapFolder.",
    )
    parser.add_argument(
        "--mapName",
        type=str,
        default="",
        help="Map name without .map extension.",
    )
    parser.add_argument(
        "--mapFolder",
        type=str,
        default="",
        help="Folder containing map files. Defaults to root maps/small/maps or maps/large/maps.",
    )
    parser.add_argument(
        "--scenFile",
        type=str,
        default="",
        help="Path to a .scen file for goals and optional large-agent sizes.",
    )
    parser.add_argument(
        "--agentMode",
        choices=["auto", "small", "large"],
        default="auto",
        help="Rendering mode. Auto uses scenario sizes and map location.",
    )
    parser.add_argument(
        "--largeAgents",
        action="store_true",
        help="Shortcut for --agentMode large.",
    )
    parser.add_argument(
        "--outputGif",
        type=str,
        default="animation.gif",
        help="Path to the output GIF file.",
    )
    parser.add_argument(
        "--tmpFolderToSaveImages",
        type=str,
        default="tmp_animation_frames",
        help="Temporary folder for rendered frames.",
    )
    parser.add_argument(
        "--endHoldFrames",
        type=int,
        default=40,
        help="Number of repeated final frames to append.",
    )

    create_animation(parser.parse_args())
