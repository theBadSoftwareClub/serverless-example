import math
import numpy
import pprint
import json

# import os
import logging
from numpy.random import choice
from math import sin, cos, radians, degrees
from shapely.geometry import (
    Point as sh_Point,
    LineString as sh_LineString,
    MultiPoint,
    Polygon,
)
from shapely.ops import nearest_points, triangulate

logger = logging.getLogger()
logger.setLevel(logging.INFO)
pp = pprint.PrettyPrinter(indent=4)


# reference functions that work directly with a tile instead of referencing self are outside  the class, even though they might be specific to that class


def el_from_tile(tile, point):
    for edge in tile["left_route"]["edges"]:
        if edge["start_point"]["location"] == point:
            return edge["start_point"]["elevation"]
        elif edge["end_point"]["location"] == point:
            return edge["end_point"]["elevation"]
    for edge in tile["right_route"]["edges"]:
        if edge["start_point"]["location"] == point:
            return edge["start_point"]["elevation"]
    print("debug")


class Mtn:
    MapPlan: object

    def __init__(self, document):

        self.inputs = document
        # this demo sketch has some prescribed properties to be executed in a semi-dynamic order, but maybe these
        # will need to be overridden by their local situation?

        self.tileTypes = [
            {
                "name": "a",
                "top_section": {"size": 2, "attributes": {"primary_motion": "sweepup"}},
                "bottom_section": {
                    "size": 4,
                    "attributes": {"primary_motion": "slopedown"},
                },
            },
            {
                "name": "b",
                "top_section": {
                    "size": 2,
                    "attributes": {"primary_motion": "slopedown"},
                },
                "bottom_section": {
                    "size": 4,
                    "attributes": {"primary_motion": "slopedown"},
                },
            },
            {
                "name": "c",
                "top_section": {
                    "size": 2,
                    "attributes": {"primary_motion": "slopedown"},
                },
                "bottom_section": {
                    "size": 4,
                    "attributes": {"primary_motion": "bulgedown"},
                },
            },
            {
                "name": "d",
                "top_section": {
                    "size": 2,
                    "attributes": {"primary_motion": "slopedown"},
                },
                "bottom_section": {
                    "size": 4,
                    "attributes": {"primary_motion": "evenout"},
                },
            },
        ]

        self.tileSequences = [
            {
                "name": "peak",
                "type": "direct",
                "sequence": ["a", "a", "a"],
                "stretch": 0.25,
                "bend": {"direction": "either", "amount": 0.00},
                "fuzz": 0.00,
            },
            {
                "name": "high-slope",
                "type": "shuffle",
                "types": ["a", "b", "c"],
                "weights": [20, 30, 15],
                "stretch": 0.10,
                "bend": {"direction": "either", "amount": 0.20},
                "fuzz": 0.00,
            },
            {
                "name": "low-slope",
                "type": "shuffle",
                "types": ["a", "b", "c", "d"],
                "weights": [10, 20, 15, 40],
                "stretch": 0.33,
                "bend": {"direction": "either", "amount": 0.00},
                "fuzz": 0.00,
            },
        ]

        # a story vector has high-level information about how a measure (elevation)
        # changes in relationship to a 'vector' (which I am using a little incorrectly, because I am recording it with
        # two points, instead of a point and a distance, which would be more correct)]
        # the one being instantiated here is a primary one to start the sketch with
        # after tiles are created that touch every part of this vector, we still want to make more tiles beyond that,
        # so some 'child vectors' will need to me made to make the subsidiary changes between this one to guide the
        # elevation changes in the remaining areas of the sketch

        self.storyVectors = [
            {
                "name": "Mtn_a",
                "type": "direct",
                "sloping": "even",
                "start_point": (0, 0),
                "end_point": (1000, 2000),
                "approximate_beats": 30,
                "start_el": 10000,
                "end_el": 10,
            }
        ]

        self.tilePlan = [
            {"phase": "peak", "site_selection": "at_start"},
            {
                "phase": "high-slope",
                "site_selection": "highest_near_story",
                "iterations": 3,
            },
            {
                "phase": "low-slope",
                "site_selection": "highest_near_story",
                "iterations": 3,
            },
        ]

        self.canvas = {"width": 800, "height": 1000}

        if self.canvas["height"] > self.canvas["width"]:
            # the safe len is a length long enough to land an endpoint of a line outside the canvas
            self.safe_len = self.canvas["height"] * math.sqrt(2)
        else:
            self.safe_len = self.canvas["width"] * math.sqrt(2)

        # some variables relate to sketch-wide limits on behavioir
        self.tile_bend_max = 60

        self.sites = []

        # pretty much all data that is referenced during generation should be stored in a verbose format in a tiles
        # dict, then croiss referenced with a bunch of different list expressions to index for different purposes

        tile_test_value = {
            "start_point": {"location": (0, 0), "elevation": 10000},
            "end_point": {"location": (0, 0), "elevation": 9700},
            "center_point": {"location": (0, 0), "elevation": 9850},
            "right_route": {
                "edges": [
                    {
                        "start_point": {"location": (0, 0), "elevation": 10000},
                        "end_point": {"location": (0, 0), "elevation": 9900},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 10000},
                            {"location": (0, 0), "elevation": 9950},
                            {"location": (0, 0), "elevation": 9900},
                        ],
                    },
                    {
                        "start_point": {"location": (0, 0), "elevation": 9900},
                        "end_point": {"location": (0, 0), "elevation": 9800},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 9900},
                            {"location": (0, 0), "elevation": 9850},
                            {"location": (0, 0), "elevation": 9800},
                        ],
                    },
                    {
                        "start_point": {"location": (0, 0), "elevation": 9800},
                        "end_point": {"location": (0, 0), "elevation": 9700},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 9800},
                            {"location": (0, 0), "elevation": 9750},
                            {"location": (0, 0), "elevation": 9700},
                        ],
                    },
                ]
            },
            "left_route": {
                "edges": [
                    {
                        "start_point": {"location": (0, 0), "elevation": 10000},
                        "end_point": {"location": (0, 0), "elevation": 9900},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 10000},
                            {"location": (0, 0), "elevation": 9950},
                            {"location": (0, 0), "elevation": 9900},
                        ],
                    },
                    {
                        "start_point": {"location": (0, 0), "elevation": 9900},
                        "end_point": {"location": (0, 0), "elevation": 9800},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 9900},
                            {"location": (0, 0), "elevation": 9850},
                            {"location": (0, 0), "elevation": 9800},
                        ],
                    },
                    {
                        "start_point": {"location": (0, 0), "elevation": 9800},
                        "end_point": {"location": (0, 0), "elevation": 9700},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 9800},
                            {"location": (0, 0), "elevation": 9750},
                            {"location": (0, 0), "elevation": 9700},
                        ],
                    },
                ]
            },
            "center_route": {
                "edges": [
                    {
                        "start_point": {"location": (0, 0), "elevation": 10000},
                        "end_point": {"location": (0, 0), "elevation": 9850},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 10000},
                            {"location": (0, 0), "elevation": 9950},
                            {"location": (0, 0), "elevation": 9850},
                        ],
                    },
                    {
                        "start_point": {"location": (0, 0), "elevation": 9850},
                        "end_point": {"location": (0, 0), "elevation": 9700},
                        "edge_points": [
                            {"location": (0, 0), "elevation": 9850},
                            {"location": (0, 0), "elevation": 9775},
                            {"location": (0, 0), "elevation": 9700},
                        ],
                    },
                ]
            },
        }
        self.tiles = []

        # different list expressions should reference the tile dict for different purposes
        # right_edges = [
        #     [(tile['right_route']['edges'][i]['start_point']['location'],
        #       tile['right_route']['edges'][i]['end_point']['location']) for i in
        #      range(len(tile['right_route']['edges']))] for tile
        #     in self.tiles]
        # left_edges = [
        #     [(tile['right_route']['edges'][i]['start_point']['location'],
        #       tile['right_route']['edges'][i]['end_point']['location']) for i in
        #      range(len(tile['right_route']['edges']))] for tile
        #     in self.tiles]

        self.right_edge_points = [
            [
                tile["right_route"]["edges"][i]["start_point"]["location"]
                for i in range(len(tile["right_route"]["edges"]))
            ]
            for tile in self.tiles
        ]

        self.left_edge_points = [
            [
                tile["left_route"]["edges"][i]["start_point"]["location"]
                for i in range(len(tile["right_route"]["edges"]))
            ]
            for tile in self.tiles
        ]

        self.steps = []

        # in the future, there will be multiple vectors in the mix
        primary_vector = self.storyVectors[0]
        primary_distance = sh_Point(primary_vector["start_point"]).distance(
            sh_Point(primary_vector["end_point"])
        )
        # default span should be the default distance from the start to end of a hex on this sketch
        # if it were a regular hexagon, the length of each side would equal half of this length
        self.default_span = primary_distance / primary_vector["approximate_beats"]

        # some default or reference values might be used throughout the sketch
        primary_vector_el_change = abs(
            primary_vector["start_el"] - primary_vector["end_el"]
        )

        if primary_vector["sloping"] == "even":
            self.default_el_span = (
                primary_vector_el_change / primary_vector["approximate_beats"]
            )

        # before getting into the proper generation process, we want to make two 'sites' to start from
        angle_a = angle_of(primary_vector["start_point"], primary_vector["end_point"])
        angle_b = angle_a - 120
        angle_c = angle_a + 120

        new_point_a = plot(
            primary_vector["start_point"], (self.default_span / 2), angle_a
        )
        new_point_b = plot(
            primary_vector["start_point"], (self.default_span / 2), angle_b
        )
        new_point_c = plot(
            primary_vector["start_point"], (self.default_span / 2), angle_c
        )

        new_site_a = {}
        new_site_b = {}

        # both of the initial sites start from the same point
        new_site_a["location"] = primary_vector["start_point"]
        new_site_b["location"] = primary_vector["start_point"]

        new_site_a["elevation"] = primary_vector["start_el"]
        new_site_b["elevation"] = primary_vector["start_el"]

        # a distinction between 'left' and 'right' edges is to keep straight what direction angles need to change in
        # to make a hexagon

        # this is the first use of default_el_span
        # which is the initial approximate distance each tile should change from start to end
        # so if we are stubbing in an el here for the first lef of a route, it would be an approximate 1/3 of that total
        new_site_a["left_edges"] = [
            {
                "start_point": {
                    "location": primary_vector["start_point"],
                    "elevation": primary_vector["start_el"],
                },
                "end_point": {
                    "location": new_point_b,
                    "elevation": primary_vector["start_el"]
                    - (self.default_el_span / 3),
                },
            }
        ]

        new_site_a["right_edges"] = [
            {
                "start_point": {
                    "location": primary_vector["start_point"],
                    "elevation": primary_vector["start_el"],
                },
                "end_point": {
                    "location": new_point_a,
                    "elevation": primary_vector["start_el"]
                    - (self.default_el_span / 3),
                },
            }
        ]

        new_site_b["left_edges"] = [
            {
                "start_point": {
                    "location": primary_vector["start_point"],
                    "elevation": primary_vector["start_el"],
                },
                "end_point": {
                    "location": new_point_a,
                    "elevation": primary_vector["start_el"]
                    - (self.default_el_span / 3),
                },
            }
        ]

        new_site_b["right_edges"] = [
            {
                "start_point": {
                    "location": primary_vector["start_point"],
                    "elevation": primary_vector["start_el"],
                },
                "end_point": {
                    "location": new_point_c,
                    "elevation": primary_vector["start_el"]
                    - (self.default_el_span / 3),
                },
            }
        ]

        self.sites.append(new_site_a)
        self.sites.append(new_site_b)

        print("ready to start iterating through phases ... ")
        for phase in self.tilePlan:
            # print('db')

            tile_sequence = [
                seq for seq in self.tileSequences if seq["name"] == phase["phase"]
            ][0]
            print("starting phase: ", phase["phase"])

            # the number of iterations in the phase can be a parameter with the phase
            # or the tile sequence, might have a fixed number of tiles that are always needed for that sequence

            if "iterations" in phase:
                n = phase["iterations"]
            elif "sequence" in tile_sequence:
                n = len(tile_sequence["sequence"])

            for i in range(n):
                # the tile type might be specified by the sequence, or chosen from a list of options in a 'types' array
                if "sequence" in tile_sequence:
                    tile_type = tile_sequence["sequence"][i]

                elif "types" in tile_sequence:
                    tile_type = choice(
                        tile_sequence["types"], 1, tile_sequence["weights"]
                    )

                site = self.sites[-1]

                if (
                    site["left_edges"][-1]["end_point"]["elevation"] > site["elevation"]
                    or site["right_edges"][-1]["end_point"]["elevation"]
                    > site["elevation"]
                ):
                    print("tilted site")
                    # the answer to a tilted site may be to reposition the ref at the highest point, then re-make the
                    # left and right arms. a third arm will need to be added

                self.sites.remove(site)

                new_tile = self.draw_tile(site, tile_type, tile_sequence)

                print("validate tile")

                self.tiles.append(new_tile)
                self.draw_steps()
                self.add_new_sites(new_tile)

                # early termination for development
                if len(self.tiles) == 6:
                    return

    # these functions are references of the tile dict. the tile dict should always be the first version of truth,
    # getting updates and used for debugging, these functions should return the same data pivoted into different formats
    def draw_tile(self, site, tile_type, tile_sequence):

        new_tile = {}
        new_tile["start_point"] = {}
        new_tile["center_point"] = {}
        new_tile["end_point"] = {}
        new_tile["left_route"] = {}

        new_tile["center_route"] = {}
        new_tile["center_route"]["edges"] = []
        new_tile["right_route"] = {}
        new_tile["right_route"]["edges"] = []

        # some properties of this tile will come from the tile type, referenced from the placement
        tile_type = [type for type in self.tileTypes if type["name"] == tile_type][0]

        # start point, and left and right edges of top section are copied from site
        new_tile["start_point"]["location"] = site["location"]
        new_tile["start_point"]["elevation"] = site["elevation"]
        new_tile["left_route"]["edges"] = site["left_edges"]
        new_tile["right_route"]["edges"] = site["right_edges"]

        print("check els")

        # there could be a 3-sided site that would lead to a larger top section?
        top_section_size = len(new_tile["left_route"]["edges"]) + len(
            new_tile["right_route"]["edges"]
        )
        bottom_section_size = 6 - top_section_size
        # the center of the top section will be derived from the top-section edges
        center_angle = bow_line_angle(
            new_tile["start_point"]["location"],
            new_tile["left_route"]["edges"][-1]["end_point"]["location"],
            new_tile["right_route"]["edges"][-1]["end_point"]["location"],
        )

        # center length initially comes from the default span, but when sites are made of elongated sides,
        # an alternate method may be needed to ensure it is not too short?
        top_section_base_line = sh_LineString(
            [
                sh_Point(new_tile["left_route"]["edges"][-1]["end_point"]["location"]),
                sh_Point(new_tile["right_route"]["edges"][-1]["end_point"]["location"]),
            ]
        )
        base_line_center = top_section_base_line.interpolate(0.5, normalized=True)
        alternate_top_section_span = sh_Point(
            new_tile["start_point"]["location"]
        ).distance(base_line_center)

        # is default span /2 a minimum span? is there something better for a minimum span?
        if (self.default_span / 2) > alternate_top_section_span:
            center_length = self.default_span / 2
        else:
            center_length = alternate_top_section_span

        center_angle, center_length = self.apply_sbn(
            center_angle, center_length, top_section_size, "top", tile_sequence
        )

        new_tile["center_point"]["location"] = plot(
            new_tile["start_point"]["location"], center_length, center_angle
        )
        new_tile["center_point"]["elevation"] = new_tile["start_point"]["elevation"] - (
            self.default_el_span / 2
        )
        new_tile["center_route"]["edges"].append(
            {
                "start_point": new_tile["start_point"],
                "end_point": new_tile["center_point"],
            }
        )

        # the center of the bottom section comes right after the center of the first
        # the same function to apply stretch, bend, and noise to the center angle and length,
        # but with the section size for the bottom section
        lower_center_angle, lower_center_length = self.apply_sbn(
            center_angle, center_length, bottom_section_size, "bottom", tile_sequence
        )

        new_tile["end_point"]["location"] = plot(
            new_tile["center_point"]["location"],
            lower_center_length,
            lower_center_angle,
        )
        new_tile["end_point"]["elevation"] = new_tile["center_point"]["elevation"] - (
            self.default_el_span / 2
        )
        new_tile["center_route"]["edges"].append(
            {
                "start_point": new_tile["center_point"],
                "end_point": new_tile["end_point"],
            }
        )

        print("check els")
        # now the tile should have the top section and both center sections complete,
        # with the center section expressing the bend, stretch, noise, etc., of the tile
        # the last thing to do is make the lower section edges, which should mainly accommodate and connect

        # complete left route
        # if the top-left had one section, the bottom-left has two
        if len(new_tile["left_route"]["edges"]) == 1:
            # making two edges
            new_edge_a, new_edge_b = self.two_edge_section(new_tile, "left")
            new_tile["left_route"]["edges"].append(new_edge_a)
            new_tile["left_route"]["edges"].append(new_edge_b)
        else:
            print("one - edge section")

        # complete right route
        if len(new_tile["right_route"]["edges"]) == 1:
            # making two edges
            new_edge_a, new_edge_b = self.two_edge_section(new_tile, "right")
            new_tile["right_route"]["edges"].append(new_edge_a)
            new_tile["right_route"]["edges"].append(new_edge_b)
        else:
            print("one - edge section")

        return new_tile

    def tile_edge_points(self, tile):
        # print('debug')
        left_points = [
            edge["start_point"]["location"] for edge in tile["left_route"]["edges"]
        ]
        right_points = [
            edge["end_point"]["location"] for edge in tile["right_route"]["edges"]
        ]
        right_points.reverse()
        return left_points + right_points

    def tile_point_list(self):
        # returns a nested list of the points in each tile
        # the way to get a good list of 6 points that go in a clockwise order around the edge of the tile,
        # is to combine the start points of the left edge, then add the end-points of the right edge, in reverse
        return [self.tile_edge_points(tile) for tile in self.tiles]

    # narrowing down the scope of functions to search from a single reference point may be helpful
    def sites_at_point(self, ref_point):
        all_tile_edge_points = self.tile_point_list()
        filtered_tile_edge_points = [
            tile for tile in all_tile_edge_points if ref_point in tile
        ]

        # there can only be a site with this point as the origin if it is on the edge of exactly two tiles
        if len(filtered_tile_edge_points) == 2:
            # by a rule of the sketch behavior, we are jumping here to assume that if one point shares two tiles,
            # at least a second point does as well
            first_tile = filtered_tile_edge_points[0]
            second_tile = filtered_tile_edge_points[1]

            # the 'other point' is the second point that shares these two tiles, that is not the rood of the site
            other_point = [
                point
                for point in first_tile
                if point in second_tile and point != ref_point
            ][0]

            # the points that make up the other ends of the site arms are next to the ref point in their array,
            # but not the same as the 'other point'
            first_tile_idx = first_tile.index(ref_point)
            if first_tile_idx == 5:
                first_tile_next_point = first_tile[0]
            else:
                first_tile_next_point = first_tile[first_tile_idx + 1]

            if first_tile_idx == 0:
                first_tile_previous_point = first_tile[5]
            else:
                first_tile_previous_point = first_tile[first_tile_idx - 1]

            second_tile_idx = second_tile.index(ref_point)

            if second_tile_idx == 5:
                second_tile_next_point = second_tile[0]
            else:
                second_tile_next_point = second_tile[second_tile_idx + 1]

            if second_tile_idx == 0:
                second_tile_previous_point = second_tile[5]
            else:
                second_tile_previous_point = second_tile[second_tile_idx - 1]

            if (
                first_tile_previous_point != other_point
                and first_tile_previous_point != ref_point
            ):
                first_tile_end = first_tile_previous_point

            if (
                first_tile_next_point != other_point
                and first_tile_next_point != ref_point
            ):
                first_tile_end = first_tile_next_point

            if (
                second_tile_previous_point != other_point
                and second_tile_previous_point != ref_point
            ):
                second_tile_end = second_tile_previous_point

            if (
                second_tile_next_point != other_point
                and second_tile_next_point != ref_point
            ):
                second_tile_end = second_tile_next_point

            first_tile_ref = [
                tile
                for tile in self.tiles
                if tile["start_point"]["location"] == first_tile[0]
                and tile["end_point"]["location"] == first_tile[3]
            ][0]
            second_tile_ref = [
                tile
                for tile in self.tiles
                if tile["start_point"]["location"] == second_tile[0]
                and tile["end_point"]["location"] == second_tile[3]
            ][0]

            # print('debug')
            # to find left and right

            # one test line is drawn from ref_point along the angle of the first end
            test_line_a = sh_LineString([ref_point, first_tile_end])
            # a second test lone along the other end
            test_line_b = sh_LineString([ref_point, second_tile_end])
            # a center test line is drawn from ref point along the angle of other _point, ref_point
            center_angle = angle_of(other_point, ref_point)

            if test_line_a.length < test_line_b.length:
                test_distance = test_line_a.length / 2
            else:
                test_distance = test_line_b.length / 2
            # a line perpendicular to the test line is intended to intersect the left side of the site
            center_test_point = plot(ref_point, test_distance, center_angle)
            perpendicular_angle = center_angle - 90
            test_line_end = plot(center_test_point, self.safe_len, perpendicular_angle)
            test_line = sh_LineString([center_test_point, test_line_end])

            if test_line.intersection(test_line_a).is_empty:
                print("second tile is the left")
                right_tile_end = first_tile_end
                left_tile_end = second_tile_end
                left_tile_ref = second_tile_ref
                right_tile_ref = first_tile_ref
            else:
                print("first tile is the right")
                right_tile_end = second_tile_end
                left_tile_end = first_tile_end
                left_tile_ref = first_tile_ref
                right_tile_ref = second_tile_ref

            # check before making the site is to see if this is in fact already part of an existing site
            for site in self.sites:
                if site["right_edges"][0]["end_point"]["location"] == ref_point:
                    site["right_edges"].append(
                        {
                            "start_point": {
                                "location": ref_point,
                                "elevation": el_from_tile(right_tile_ref, ref_point),
                            },
                            "end_point": {
                                "location": right_tile_end,
                                "elevation": el_from_tile(
                                    right_tile_ref, right_tile_end
                                ),
                            },
                        }
                    )
                    return ref_point
                elif site["left_edges"][0]["end_point"]["location"] == ref_point:

                    site["left_edges"].append(
                        {
                            "start_point": {
                                "location": ref_point,
                                "elevation": el_from_tile(left_tile_ref, ref_point),
                            },
                            "end_point": {
                                "location": left_tile_end,
                                "elevation": el_from_tile(left_tile_ref, left_tile_end),
                            },
                        }
                    )
                    return ref_point

            new_site = {}

            # both of the initial sites start from the same point
            new_site["location"] = ref_point

            new_site["elevation"] = el_from_tile(first_tile_ref, ref_point)

            # a distinction between 'left' and 'right' edges is to keep straight what direction angles need to change in
            # to make a hexagon
            new_site["left_edges"] = [
                {
                    "start_point": {
                        "location": ref_point,
                        "elevation": new_site["elevation"],
                    },
                    "end_point": {
                        "location": left_tile_end,
                        "elevation": el_from_tile(left_tile_ref, left_tile_end),
                    },
                }
            ]

            new_site["right_edges"] = [
                {
                    "start_point": {
                        "location": ref_point,
                        "elevation": new_site["elevation"],
                    },
                    "end_point": {
                        "location": right_tile_end,
                        "elevation": el_from_tile(right_tile_ref, right_tile_end),
                    },
                }
            ]

            if (
                new_site["right_edges"][-1]["end_point"]["elevation"]
                > new_site["elevation"]
            ):
                print("right edge slanting, need to shift this site")
                # ... or just not use it ? eventually a tile will be added on the other side and I will finally be
                # able ot get a 'three sided site'
                # without having to do any odd things to ' hang a site' out in the sketch in an awkward way
                return ref_point

            if (
                new_site["left_edges"][-1]["end_point"]["elevation"]
                > new_site["elevation"]
            ):
                print("left edge slanting, need to shift this site")
                return ref_point

            self.sites.append(new_site)

        return ref_point

    def add_new_sites(self, new_tile):

        edge_points = self.tile_edge_points(new_tile)
        for point in edge_points:
            sites = self.sites_at_point(point)

        return

    def draw_steps(self):
        self.steps = []
        for tile in self.tiles:
            new_step = {}
            right_route_edges = [
                (
                    tile["right_route"]["edges"][i]["start_point"]["location"],
                    tile["right_route"]["edges"][i]["end_point"]["location"],
                )
                for i in range(len(tile["right_route"]["edges"]))
            ]
            left_route_edges = [
                (
                    tile["left_route"]["edges"][i]["start_point"]["location"],
                    tile["left_route"]["edges"][i]["end_point"]["location"],
                )
                for i in range(len(tile["left_route"]["edges"]))
            ]
            center_route_edges = [
                (
                    tile["center_route"]["edges"][i]["start_point"]["location"],
                    tile["center_route"]["edges"][i]["end_point"]["location"],
                )
                for i in range(len(tile["center_route"]["edges"]))
            ]
            new_step["permanent"] = json.dumps(left_route_edges + right_route_edges)
            new_step["secondary"] = json.dumps(center_route_edges)
            self.steps.append(new_step)

    def two_edge_section(self, new_tile, orientation):

        # a line connecting the end of the top section with the end of the center line makes the base of a triangle

        #

        if orientation == "left":
            default_angle_offset = 60
            route_name = "left_route"
        elif orientation == "right":
            default_angle_offset = -60
            route_name = "right_route"

        # the first direction is one 60 degrees inwards from the trajectory of the end of the top section
        top_edge_dir = angle_of(
            new_tile[route_name]["edges"][-1]["start_point"]["location"],
            new_tile[route_name]["edges"][-1]["end_point"]["location"],
        )
        try_dir_a = correct_angle(top_edge_dir) + default_angle_offset
        # the second direction is one 60 degrees outwards from the reverse of the end of the center route
        center_rev_dir = angle_of(
            new_tile["center_route"]["edges"][-1]["end_point"]["location"],
            new_tile["center_route"]["edges"][-1]["start_point"]["location"],
        )
        try_dir_b = correct_angle(center_rev_dir) + default_angle_offset

        safe_end_a = plot(
            new_tile[route_name]["edges"][-1]["end_point"]["location"],
            self.safe_len,
            try_dir_a,
        )
        safe_end_b = plot(
            new_tile["center_route"]["edges"][-1]["end_point"]["location"],
            self.safe_len,
            try_dir_b,
        )
        # the intersection of the two lines is meant to give a meeting point that fits the boundaries
        # of the hexagon, and is giving a known 180 degree angle to one of the joints in the left route,
        # and half of a known 180 degrees to the joint at the end of the center route
        try_point_a = sh_LineString(
            [new_tile[route_name]["edges"][-1]["end_point"]["location"], safe_end_a]
        ).intersection(
            sh_LineString(
                [
                    new_tile["center_route"]["edges"][-1]["end_point"]["location"],
                    safe_end_b,
                ]
            )
        )

        # print('db')
        # elevation is an average of the points being connected by the two sections
        try_el = (
            new_tile["center_route"]["edges"][-1]["end_point"]["elevation"]
            + new_tile[route_name]["edges"][-1]["end_point"]["elevation"]
        ) / 2

        # the location of this point is the big decision of this part
        new_point = {"location": try_point_a.coords[0], "elevation": try_el}

        new_edge_a = {}
        new_edge_a["start_point"] = new_tile[route_name]["edges"][-1]["end_point"]
        new_edge_a["end_point"] = new_point

        new_edge_b = {}
        new_edge_b["start_point"] = new_point
        new_edge_b["end_point"] = new_tile["center_route"]["edges"][-1]["end_point"]

        return new_edge_a, new_edge_b

    def apply_sbn(self, angle, length, section_size, section, tile_sequence):
        # stretch, bend, annd noise are attiributes that
        if tile_sequence["bend"]["amount"] > 0.00 and section == "bottom":
            print("gotta bend")
            # bend means including an angle to the center line
            # there might be a danger of malforming the edge of the hex if we over-bend
            if tile_sequence["bend"]["direction"] == "either":
                if choice(2, 1) == 1:
                    angle = angle + (
                        tile_sequence["bend"]["amount"] * self.tile_bend_max
                    )
                else:
                    angle = angle - (
                        tile_sequence["bend"]["amount"] * self.tile_bend_max
                    )
            elif tile_sequence["bend"]["direction"] == "clockwise":
                angle = angle + (tile_sequence["bend"]["amount"] * self.tile_bend_max)
            elif tile_sequence["bend"]["direction"] == "counter-clockwise":
                angle = angle - (tile_sequence["bend"]["amount"] * self.tile_bend_max)

        if tile_sequence["stretch"] != 0.00:
            if section_size == 4:
                # if the section size is 4, that means that this one length needs to express the whole stretch
                length = length + (length * tile_sequence["stretch"])
            elif section_size == 3:
                # if the section size is 3, the stretch is split between both sections
                length = length + ((length * tile_sequence["stretch"]) / 2)

        return angle, length


def correct_angle(numeric_angle):
    if numeric_angle > 360:
        numeric_angle = numeric_angle % 360

    if numeric_angle < -360:
        numeric_angle = numeric_angle % 360

    if numeric_angle > 180:
        numeric_angle = -180 + (numeric_angle - 180)

    if numeric_angle < -180:
        # 220 = -140
        numeric_angle = 180 - (-180 - numeric_angle)

    return numeric_angle


def bow_line_angle(origin, anchor_a, anchor_b):
    # function takes three points: an anchor point that the line originates from, and two 'anchor points' that
    # provide reference
    # a 'bow line is drawn between the two reference points
    bow_line_angle = angle_of(anchor_a, anchor_b)
    bow_line_length = sh_Point(anchor_a).distance(sh_Point(anchor_b))
    bow_target_point = plot(anchor_a, (bow_line_length / 2), bow_line_angle)

    # the angle of a line from the origin through the midpoint of the reference segment is returned
    return angle_of(origin, bow_target_point)


def plot(pt, dis, ang):
    # returns a new point given a starting point, a distance, and an arc (direction)
    theta_rad = radians(ang)
    # print('degrees: ', ang, 'radians: ', theta_rad)
    result = round(pt[0] + dis * cos(theta_rad)), round(pt[1] + dis * sin(theta_rad))
    # print ('point: ', pt, 'dist: ', dis, 'ang: ', ang, 'theta_rad: ', theta_rad, 'result: ', result)
    return result


def angle_of(origin, destination):
    return round(
        degrees(math.atan2((destination[1] - origin[1]), (destination[0] - origin[0])))
    )
