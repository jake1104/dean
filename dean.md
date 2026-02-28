```mermaid
graph TD

    %% Style Definitions
    classDef modStyle fill:#f9f9f9,stroke:#333,stroke-width:2px
    classDef clsStyle fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef funcStyle fill:#f1f8e9,stroke:#33691e,stroke-width:1px,stroke-dasharray: 5 5
    classDef extStyle fill:#fff3e0,stroke:#e65100,stroke-width:1px

        subgraph SG_N_dean ["dean"]
            N_dean["[dean]"]
            subgraph SG_N_dean_analyzer ["analyzer"]
                N_dean_analyzer["[dean.analyzer]"]
                subgraph SG_N_dean_analyzer_base ["base"]
                    N_dean_analyzer_base_PythonProjectAnalyzer(["PythonProjectAnalyzer"])
                    N_dean_analyzer_base___init__{"__init__"}
                    N_dean_analyzer_base__pre_scan{"_pre_scan"}
                    N_dean_analyzer_base_is_internal{"is_internal"}
                    N_dean_analyzer_base__resolve_name{"_resolve_name"}
                    N_dean_analyzer_base_analyze{"analyze"}
                    N_dean_analyzer_base_calculate_audit_score{"calculate_audit_score"}
                    N_dean_analyzer_base_find_dead_code{"find_dead_code"}
                    N_dean_analyzer_base_find_cycles{"find_cycles"}
                    N_dean_analyzer_base_find_impact{"find_impact"}
                    N_dean_analyzer_base_find_layer_violations{"find_layer_violations"}
                    N_dean_analyzer_base["[dean.analyzer.base]"]
                end
                subgraph SG_N_dean_analyzer_dead_code ["dead_code"]
                    N_dean_analyzer_dead_code_find_dead_code{"find_dead_code"}
                    N_dean_analyzer_dead_code["[dean.analyzer.dead_code]"]
                end
                subgraph SG_N_dean_analyzer_graph_metrics ["graph_metrics"]
                    N_dean_analyzer_graph_metrics_find_sccs{"find_sccs"}
                    N_dean_analyzer_graph_metrics_calculate_centrality{"calculate_centrality"}
                    N_dean_analyzer_graph_metrics_calculate_max_depth{"calculate_max_depth"}
                    N_dean_analyzer_graph_metrics_strongconnect{"strongconnect"}
                    N_dean_analyzer_graph_metrics_get_depth{"get_depth"}
                    N_dean_analyzer_graph_metrics["[dean.analyzer.graph_metrics]"]
                end
                subgraph SG_N_dean_analyzer_health ["health"]
                    N_dean_analyzer_health_calculate_audit_score{"calculate_audit_score"}
                    N_dean_analyzer_health["[dean.analyzer.health]"]
                end
                subgraph SG_N_dean_analyzer_impact ["impact"]
                    N_dean_analyzer_impact_find_impact{"find_impact"}
                    N_dean_analyzer_impact["[dean.analyzer.impact]"]
                end
                subgraph SG_N_dean_analyzer_resolver ["resolver"]
                    N_dean_analyzer_resolver_is_internal{"is_internal"}
                    N_dean_analyzer_resolver_resolve_name{"resolve_name"}
                    N_dean_analyzer_resolver["[dean.analyzer.resolver]"]
                end
                subgraph SG_N_dean_analyzer_rules ["rules"]
                    N_dean_analyzer_rules_find_layer_violations{"find_layer_violations"}
                    N_dean_analyzer_rules["[dean.analyzer.rules]"]
                end
                subgraph SG_N_dean_analyzer_scanner ["scanner"]
                    N_dean_analyzer_scanner_analyze_project{"analyze_project"}
                    N_dean_analyzer_scanner["[dean.analyzer.scanner]"]
                end
            end
            subgraph SG_N_dean_cli ["cli"]
                N_dean_cli_setup_logging{"setup_logging"}
                N_dean_cli_main{"main"}
                N_dean_cli_run_analyze{"run_analyze"}
                N_dean_cli_run_audit{"run_audit"}
                N_dean_cli_run_impact{"run_impact"}
                N_dean_cli_run_deadcode{"run_deadcode"}
                N_dean_cli_run_cycle{"run_cycle"}
                N_dean_cli["[dean.cli]"]
            end
            subgraph SG_N_dean_graph ["graph"]
                N_dean_graph_ProjectGraph(["ProjectGraph"])
                N_dean_graph___init__{"__init__"}
                N_dean_graph_build{"build"}
                N_dean_graph__add_node{"_add_node"}
                N_dean_graph__build_depth_limited{"_build_depth_limited"}
                N_dean_graph__find_module{"_find_module"}
                N_dean_graph__detect_type{"_detect_type"}
                N_dean_graph__safe_id{"_safe_id"}
                N_dean_graph_to_mermaid{"to_mermaid"}
                N_dean_graph_to_json{"to_json"}
                N_dean_graph_to_text{"to_text"}
                N_dean_graph_to_dot{"to_dot"}
                N_dean_graph__find_best_node_id{"_find_best_node_id"}
                N_dean_graph_render_tree{"render_tree"}
                N_dean_graph_render_txt{"render_txt"}
                N_dean_graph["[dean.graph]"]
            end
        end
        subgraph SG_N_main ["main"]
            N_main_main{"main"}
            N_main["[main]"]
        end

    %% Relationships
    N_dean_cli -.->|imports| N_dean_analyzer_graph_metrics
    N_dean_cli -.->|imports| N_dean_graph
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_resolver
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_scanner
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_health
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_dead_code
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_graph_metrics
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_impact
    N_dean_analyzer_base -.->|imports| N_dean_analyzer_rules
    N_dean_analyzer_health -.->|imports| N_dean_analyzer_graph_metrics
    N_dean_analyzer_health -.->|imports| N_dean_analyzer_dead_code
    N_dean_analyzer -.->|imports| N_dean
    N_dean_cli ==>|creates| N_dean_analyzer_base_PythonProjectAnalyzer
    N_dean_cli ==>|creates| N_dean_graph_ProjectGraph
    N_dean_cli -->|calls| N_dean_analyzer
    N_dean_cli -->|calls| N_dean_graph
    N_dean_analyzer_graph_metrics -->|calls| N_dean_analyzer
    N_dean_analyzer_health -->|calls| N_dean_analyzer
    N_dean_analyzer_impact -->|calls| N_dean_analyzer
    N_dean_analyzer_scanner -->|calls| N_dean_analyzer

    %% Style Assignments
    class N_main,N_dean_cli,N_dean_graph,N_dean,N_dean_analyzer_base,N_dean_analyzer_dead_code,N_dean_analyzer_graph_metrics,N_dean_analyzer_health,N_dean_analyzer_impact,N_dean_analyzer_resolver,N_dean_analyzer_rules,N_dean_analyzer_scanner,N_dean_analyzer modStyle
    class N_dean_graph_ProjectGraph,N_dean_analyzer_base_PythonProjectAnalyzer clsStyle
    class N_main_main,N_dean_cli_setup_logging,N_dean_cli_main,N_dean_cli_run_analyze,N_dean_cli_run_audit,N_dean_cli_run_impact,N_dean_cli_run_deadcode,N_dean_cli_run_cycle,N_dean_graph___init__,N_dean_graph_build,N_dean_graph__add_node,N_dean_graph__build_depth_limited,N_dean_graph__find_module,N_dean_graph__detect_type,N_dean_graph__safe_id,N_dean_graph_to_mermaid,N_dean_graph_to_json,N_dean_graph_to_text,N_dean_graph_to_dot,N_dean_graph__find_best_node_id,N_dean_graph_render_tree,N_dean_graph_render_txt,N_dean_analyzer_base___init__,N_dean_analyzer_base__pre_scan,N_dean_analyzer_base_is_internal,N_dean_analyzer_base__resolve_name,N_dean_analyzer_base_analyze,N_dean_analyzer_base_calculate_audit_score,N_dean_analyzer_base_find_dead_code,N_dean_analyzer_base_find_cycles,N_dean_analyzer_base_find_impact,N_dean_analyzer_base_find_layer_violations,N_dean_analyzer_dead_code_find_dead_code,N_dean_analyzer_graph_metrics_find_sccs,N_dean_analyzer_graph_metrics_calculate_centrality,N_dean_analyzer_graph_metrics_calculate_max_depth,N_dean_analyzer_graph_metrics_strongconnect,N_dean_analyzer_graph_metrics_get_depth,N_dean_analyzer_health_calculate_audit_score,N_dean_analyzer_impact_find_impact,N_dean_analyzer_resolver_is_internal,N_dean_analyzer_resolver_resolve_name,N_dean_analyzer_rules_find_layer_violations,N_dean_analyzer_scanner_analyze_project funcStyle
```